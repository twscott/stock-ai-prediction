import warnings
import pickle
import pymysql
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
from sklearn.model_selection import train_test_split, GridSearchCV
from imblearn.over_sampling import SMOTE
from sklearn.metrics import classification_report, confusion_matrix, precision_recall_curve
from sqlalchemy import create_engine, text
from xgboost import XGBClassifier
from collections import Counter
import sys

# Settings
data_src = 's60'
period = '2d'
sav_path = ''
ai_save = 'xgb'
filename = f'{sav_path}xgboost_trade_ontime.sav'
random_seed = 123

# Database settings
db_settings = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "db": "sst",
    "charset": "utf8"
}

command = """
        SELECT b.transDate PredictDate, c.transDate futureDate, b.stockid, if(c.StockDiffRate >=6, 1, 0) grade,
        a.`maxPAR` s0maxPAR, a.`maxAmt` s0maxAmt, a.posAmtCnt s0pAmt, a.negAmtCnt s0nAmt, 
        a.paRatePosCnt s0pAmt2, a.paRateNegCnt s0nAmt2,
        (a.`panVol50CntPos` * 3 + a.`panVol5CntPos` - a.`panVol50CntNeg` * 3 - a.`panVol5CntNeg`) S0zhujin, 
          
        g.accLastVolRate slop20, g.accBoolRate slop60,  g.instantMass s1instantMass,  
        PriceRate(g.HPrice - g.StockPrice , g.StockPrice) HRate, PriceRate(g.StockPrice - g.LPrice, g.StockPrice) LRate, 
        priceRate(g.StockPrice, g.MA5) guai5 , priceRate(g.StockPrice, g.MA10) guai10, 
        priceRate(g.StockPrice, g.MA20) guai20 , priceRate(g.StockPrice, g.MASeason) guai60,
        g.kShadow, g.lastVolRate, g.avg5VolRate,  
    
        PriceRate(h.HPrice - h.StockPrice , h.StockPrice) hHRate, PriceRate(h.StockPrice - h.LPrice, h.StockPrice) hLRate, 
        h.kShadow hkShadow, h.lastVolRate hlastVolRate, h.avg5VolRate havg5VolRate,
        h.StockDiffRate hStockDiffRate,  h.instantMass hinstantMass, 
        RFR(h.instantRise,h.messRise,h.instantFall,h.messFall) hRFR,
        PriceRate(h.OpenPriec, h.lastPrice) hOenpRrice,

        g.StockDiffRate, b.jumpKong s0jumpKong , 
        RFR(b.instantRise,b.messRise,b.instantFall,b.messFall) s0RFR, 
        RFR(g.instantRise,g.messRise,g.instantFall,g.messFall) s1RFR, 
        PriceRate(b.OpenPriec, b.lastPrice) S0OenpRrice, 
        PriceRate(g.OpenPriec, g.lastPrice) S1PriceRate 

         FROM tradeData b 
         inner join `alertlist` a on a.`alertDate` = b.TransDate and a.stockid = b.stockid 
         inner join tradeData c on c.lastDate = b.transDate and a.stockid = c.stockid 
         INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate
         INNER JOIN tradeData h ON h.stockid = a.stockid AND h.TransDate = g.lastDate

         where 
         (a.maxAmt >= 1 ) and ( a.maxPAR >= 20)  
         and PriceRate(g.StockPrice, g.MA5) <= 10  
         and g.stockDiffRate <= 2.5 and b.stocktype <> '興櫃'  
    """

# Establish MySQL connection
def get_sql_connection():
    try:
        conn = pymysql.connect(**db_settings)
        return conn
    except Exception as ex:
        print(ex)

# Create SQLAlchemy engine
engine = create_engine(f"mysql+pymysql://{db_settings['user']}:{db_settings['password']}@{db_settings['host']}/{db_settings['db']}")

# Fetch data from the database
def get_from_db(start_date, end_date):
    conn = get_sql_connection()
    df = pd.read_sql(command, conn)
    filename = f'{sav_path}{ai_save}_{data_src}_{period}.sav'
    return df, filename

# Preprocess data
def preprocess_data(df):
    df.drop(columns=['PredictDate', 'futureDate', 'stockid'], inplace=True)
    df.fillna(df.median(), inplace=True)
    X = df.drop(columns=['grade'])
    y = df['grade']
    return X, y

# Balance the dataset using SMOTE
def balance_dataset(X_train, y_train):
    n_neighbors = min(5, len(X_train) - 1)
    smote = SMOTE(k_neighbors=n_neighbors, random_state=random_seed)
    X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)
    return X_train_balanced, y_train_balanced

# Train the XGBoost model with GridSearchCV
def train_model(X_train_balanced, y_train_balanced):
    param_grid = {
        'n_estimators': [100, 200, 300],
        'max_depth': [3, 6, 9],
        'learning_rate': [0.01, 0.1, 0.3],
        'subsample': [0.6, 0.8, 1.0],
        'colsample_bytree': [0.6, 0.8, 1.0],
        'scale_pos_weight': [1, 10, 100]  # Adjust for imbalance
    }

    xgb = XGBClassifier(random_state=random_seed, eval_metric='logloss')
    grid_search = GridSearchCV(estimator=xgb, param_grid=param_grid, scoring='f1', cv=5, verbose=1, n_jobs=-1)
    grid_search.fit(X_train_balanced, y_train_balanced)

    print("Best parameters found:", grid_search.best_params_)
    print("Best F1 score:", grid_search.best_score_)
    
    return grid_search.best_estimator_

# Evaluate the model and determine the best threshold
def evaluate_model(model, X_test, y_test):
    y_prob_test = model.predict_proba(X_test)[:, 1]
    precision, recall, thresholds = precision_recall_curve(y_test, y_prob_test)
    best_f1, best_threshold = 0, 0

    for threshold in thresholds:
        y_pred_test = (y_prob_test >= threshold).astype(int)
        report = classification_report(y_test, y_pred_test, zero_division=0, output_dict=True)
        f1 = report['1']['f1-score']
        if f1 > best_f1:
            best_f1, best_threshold = f1, threshold

    print(f"Best threshold: {best_threshold}, Best F1-Score: {best_f1}")

    y_pred_adjusted = (y_prob_test >= best_threshold).astype(int)
    conf_matrix_adjusted = confusion_matrix(y_test, y_pred_adjusted)
    
    print("Confusion Matrix with best threshold:")
    print(conf_matrix_adjusted)
    print("Classification Report with best threshold:")
    print(classification_report(y_test, y_pred_adjusted))

    return best_threshold, conf_matrix_adjusted

# Save the model
def save_model(model, filename):
    with open(filename, 'wb') as file:
        pickle.dump(model, file)

# Insert results into the database
def insert_results_to_db(conf_matrix, best_threshold, command, datatype):
    conf_matrix_str = np.array2string(conf_matrix)
    sql_insert = text("""
        INSERT INTO `ai_params` (`stockDate`, `xgMatrix`, `xgthreshold`, `sqlstr`, datatype) 
        VALUES (CURRENT_DATE, :conf_matrix_str, :best_threshold, :sql_str, :datatype) 
        ON DUPLICATE KEY UPDATE `xgMatrix` = :conf_matrix_str, `xgthreshold` = :best_threshold, `sqlstr` = :sql_str, `datatype` = :datatype;
    """)
    
    with engine.connect() as connection:
        connection.execute(sql_insert, {
            'conf_matrix_str': conf_matrix_str,
            'best_threshold': best_threshold,
            'sql_str': command,
            'datatype': datatype
        })

# Display feature importance
def display_feature_importance(model, feature_names):
    importances = model.feature_importances_
    indices = np.argsort(importances)[::-1]
    for i in range(len(feature_names)):
        print(f"{feature_names[indices[i]]}: {importances[indices[i]]}")

# Remove low importance features
def remove_low_importance_features(model, X_train_balanced, threshold=0.01):
    importances = model.feature_importances_
    low_importance_features = [feature for feature, importance in zip(X_train_balanced.columns, importances) if importance < threshold]
    X_train_reduced = X_train_balanced.drop(columns=low_importance_features)
    return X_train_reduced, low_importance_features

def main(datatype, ifShowFeature):
    print(f'\n\n*****  processing train/ xgboost/{datatype} \n\n')
    # if len(sys.argv) >= 2:
    #     datatype = sys.argv[1]
    #     ifShowFeature = int(sys.argv[2])    
    # Load and preprocess data
    df_all, filename = get_from_db('2022-07-01', '2022-12-06')
    X, y = preprocess_data(df_all)

    # Split dataset
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Balance the dataset
    X_train_balanced, y_train_balanced = balance_dataset(X_train, y_train)

    # Train the model
    model = train_model(X_train_balanced, y_train_balanced)

    if ifShowFeature:
        # Display feature importance
        feature_names = X_train.columns
        display_feature_importance(model, feature_names)
        
        # Remove low importance features and retrain the model
        X_train_reduced, low_importance_features = remove_low_importance_features(model, X_train_balanced)
        X_test_reduced = X_test.drop(columns=low_importance_features)
        model_reduced = train_model(X_train_reduced, y_train_balanced)
        best_threshold, conf_matrix_adjusted = evaluate_model(model_reduced, X_test_reduced, y_test)
    else:
        best_threshold, conf_matrix_adjusted = evaluate_model(model, X_test, y_test)

    # Save the model
    save_model(model, f'{sav_path}{datatype}_xgboost_model.pkl')

    # Insert results into the database
    insert_results_to_db(conf_matrix_adjusted, best_threshold, command, datatype)

if __name__ == "__main__":
    main('amt', 0)