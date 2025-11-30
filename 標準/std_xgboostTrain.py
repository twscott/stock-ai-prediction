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

# SQL query
sql_query = """
	SELECT b.transDate PredictDate, c.transDate futureDate, b.stockid, if(c.StockDiffRate >5, 1, 0) grade,
    a.`maxPAR` s0maxPAR, a.`maxAmt` s0maxAmt, a.posAmtCnt s0pAmt, a.negAmtCnt s0nAmt, a.paRatePosCnt s0pAmt2, a.paRateNegCnt s0nAmt2, 
	(a.`panVol50CntPos` * 3 + a.`panVol50CntNeg` - a.`panVol5CntPos` * 3 - a.`panVol5CntNeg`) S0zhujin, 
		
	f.`maxPAR` s1maxPAR, f.`maxAmt` s1maxAmt, f.posAmtCnt s1pAmt, f.negAmtCnt s1nAmt,
    f.paRatePosCnt s1pAmt2, f.paRateNegCnt s1nAmt2,
    (f.`panVol50CntPos` * 3 + f.`panVol50CntNeg` - f.`panVol5CntPos` * 3 - f.`panVol5CntNeg`) S1zhujin , 
	
    g.accLastVolRate slop20, g.accBoolRate slop60,  
    PriceRate(g.HPrice - g.StockPrice , g.StockPrice) HRate, PriceRate(g.StockPrice - g.LPrice, g.StockPrice) LRate, 
    priceRate(g.StockPrice, g.MA5) guai5 , priceRate(g.StockPrice, g.MA10) guai10, 
    priceRate(g.StockPrice, g.MA20) guai20 , priceRate(g.StockPrice, g.MASeason) guai60,
    g.kShadow, g.lastVolRate, g.avg5VolRate, 
 
    g.StockDiffRate, g.jumpKong s1jumpKong , b.jumpKong s0jumpKong , 
	RFR(b.instantRise,b.messRise,b.instantFall,b.messFall) s0RFR, 
	RFR(g.instantRise,g.messRise,g.instantFall,g.messFall) s1RFR, 
    PriceRate(b.OpenPriec, b.lastPrice) S0OenpRrice, 
    PriceRate(g.OpenPriec, g.lastPrice) S1PriceRate  
    FROM `alertlist` a
    INNER JOIN tradeData b ON a.stockid = b.stockid AND a.alertDate = b.TransDate
    INNER JOIN tradeData c ON a.stockid = c.stockid AND a.alertDate = c.lastDate
    INNER JOIN alertList f ON f.stockid = a.stockid AND f.alertDate = b.lastDate
    INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate
	
    WHERE priceRate(g.StockPrice, g.MA5) <= 3
    AND priceRate(g.StockPrice, g.MA10) <= 3
    AND g.StockDiffRate <= 1.8
    AND PriceRate(b.OpenPriec, b.lastPrice) >= 1
    AND g.lastVolRate <= 0.6 AND g.avg5VolRate <= 0.6
    ORDER BY PredictDate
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
    df = pd.read_sql(sql_query, conn)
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
def insert_results_to_db(conf_matrix, best_threshold, sql_query, datatype):
    conf_matrix_str = np.array2string(conf_matrix)
    sql_insert = text("""
        INSERT INTO `ai_params` (`stockDate`, `xgMatrix`, `xgthreshold`, `sqlstr`, datatype) 
        VALUES (CURRENT_DATE, :conf_matrix_str, :best_threshold, :sql_str, :datatype) 
        ON DUPLICATE KEY UPDATE `xgMatrix` = :conf_matrix_str, `xgthreshold` = :best_threshold, `sqlstr` = :sql_str, datatype = :datatype;
    """)
    
    with engine.connect() as connection:
        connection.execute(sql_insert.params(conf_matrix_str=conf_matrix_str, best_threshold=best_threshold, sql_str=sql_query))

def main(datatype):
    print(f'\n\n***** Processing train/{ai_save}/{data_src}/{period} \n\n')
    
    # Load and preprocess data
    df_all, filename = get_from_db('2022-07-01', '2022-12-06')
    X, y = preprocess_data(df_all)

    # Split dataset
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # Balance the dataset
    X_train_balanced, y_train_balanced = balance_dataset(X_train, y_train)

    # Train the model
    model = train_model(X_train_balanced, y_train_balanced)

    # Evaluate the model
    best_threshold, conf_matrix_adjusted = evaluate_model(model, X_test, y_test)

    # Save the model
    save_model(model, f'{sav_path}{datatype}_xgboost_model.pkl')

    # Insert results into the database
    insert_results_to_db(conf_matrix_adjusted, best_threshold, sql_query, datatype)

if __name__ == "__main__":
    main('deviation')
