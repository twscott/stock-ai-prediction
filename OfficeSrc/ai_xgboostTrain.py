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
command=''
# Database settings
db_settings = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "db": "sst",
    "charset": "utf8"
}

def fetch_sql(datatype='ai'):
    command = """
        SELECT b.stockDate AS PredictDate, a.transDate AS futureDate, a.stockid, 
        """ 
    if datatype == 'ai':
        command += "IF(a.StockDiffRate >= 6, 1, 0) AS grade, "
    elif datatype == 'ai2d':
        command += "IF(a.StockDiffRate  + y.StockDiffRate >= 16, 1, 0) AS grade, "
    elif datatype == 'aiGdn':
        command += "IF(a.StockDiffRate <= -1, 1, 0) AS grade, "
    elif datatype == 'aiGdn2':
        command += "IF(a.StockDiffRate + y.StockDiffRate <= -4, 1, 0) AS grade, "  
    command += """
            IFNULL(b.forestPredict, 0) AS amt_forest, 
            IFNULL(b.xgboostPredict, 0) AS amt_xg, 
            IFNULL(b.fscore, 0) * IFNULL(b.forestPredict, 0) + IFNULL(c.xgscore, 0) * IFNULL(b.xgboostPredict, 0) AS amt_score, 
            
            IFNULL(c.forestPredict, 0) AS pavr_forest, 
            IFNULL(c.xgboostPredict, 0) AS pavr_xg, 
            IFNULL(c.forestPredict, 0) * IFNULL(c.fscore, 0) + IFNULL(c.xgboostPredict, 0) * IFNULL(c.xgscore, 0) AS pavr_score, 
            
            IFNULL(d.forestPredict, 0) AS zhu_forest, 
            IFNULL(d.xgboostPredict, 0) AS zhu_xg, 
            IFNULL(d.forestPredict, 0) * IFNULL(d.fscore, 0) + IFNULL(d.xgboostPredict, 0) * IFNULL(d.xgscore, 0) AS zhu_score, 
            
            IFNULL(e.forestPredict, 0) AS bool_forest, 
            IFNULL(e.xgboostPredict, 0) AS bool_xg,
            IFNULL(e.forestPredict, 0) * IFNULL(e.fscore, 0) + IFNULL(e.xgboostPredict, 0) * IFNULL(e.xgscore, 0) AS bool_score,
            
            IFNULL(f.forestPredict, 0) AS ivst_forest, 
            IFNULL(f.xgboostPredict, 0) AS ivst_xg,  
            IFNULL(f.forestPredict, 0) * IFNULL(f.fscore, 0) + IFNULL(f.xgboostPredict, 0) * IFNULL(f.xgscore, 0) AS ivst_score,
            
            IFNULL(i.forestPredict, 0) AS quan_forest, 
            IFNULL(i.xgboostPredict, 0) AS quan_xg, 
            IFNULL(i.forestPredict, 0) * IFNULL(i.fscore, 0) + IFNULL(i.xgboostPredict, 0) * IFNULL(i.xgscore, 0) AS quan_score,
            """
    if datatype == 'aiGdn' or datatype == 'aiGdn2':
        command += """
            IFNULL(j.`forestPredict`, 0) AS gdn_forest, IFNULL(j.`xgboostPredict`, 0) AS gdn_xg, 
            IFNULL(j.`forestPredict`, 0) * IFNULL(j.`fscore`, 0) + IFNULL(j.`xgboostPredict`, 0) * IFNULL(j.`xgscore`, 0) AS gdn_score, 	
        """
    command += """
            g.maxAmt AS maxAmt,
            g.posAmtCnt - g.negAmtCnt AS amtDiff,
            g.paRatePosCnt - g.paRateNegCnt AS zhuDiff,
            (g.panVol50CntPos * 3 + g.panVol5CntPos - g.panVol50CntNeg * 3 - g.panVol5CntNeg) AS S0zhujin, 
            CASE a.StockType 
                WHEN '上市' THEN (TSEUP / (TSEUP + TSEDN)) 
                WHEN '上櫃' THEN (OTCUP / (OTCUP + OTCDN)) 
                WHEN '興櫃' THEN (XINUP / (XINUP + XINDN)) 
                ELSE 0.5 
            END AS dapanrate
        """
    
    command += """
        # a: 明天(預測日)，其他:今天 b:amt, c:pavr, d:zhu, e:bool, f:ivst, i:quan
        FROM tradedata a 
        LEFT JOIN ai_predict b ON a.lastDate = b.stockDate AND b.StockID = a.StockID 
        AND b.dataType = 'amt' 
        
        LEFT JOIN ai_predict c ON a.lastDate = c.stockDate AND c.StockID = a.StockID 
        AND c.dataType = 'pavr' 

        LEFT JOIN ai_predict d ON a.lastDate = d.stockDate AND d.StockID = a.StockID 
        AND d.dataType = 'zhu' 

        LEFT JOIN ai_predict e ON a.lastDate = e.stockDate AND e.StockID = a.StockID 
        AND e.dataType = 'bool' 

        LEFT JOIN ai_predict f ON a.lastDate = f.stockDate AND f.StockID = a.StockID 
        AND f.dataType = 'ivst' 

        LEFT JOIN ai_predict i ON a.lastDate = i.stockDate AND i.StockID = a.StockID 
        AND i.dataType = 'quan' """
    if datatype == 'aiGdn' or datatype == 'aiGdn2':
        command += """
        	LEFT JOIN `ai_predict` j ON a.lastDate = j.stockDate AND j.`StockID` = a.StockID 
            AND j.dataType = 'gdn'
        """
    command += """           
        INNER JOIN alertList g ON g.alertDate = a.lastDate AND g.StockID = a.StockID
        INNER JOIN dapan x ON x.dapanDate = a.lastDate """
    
    if datatype == 'ai2d' or datatype == 'aiGdn2':
        command += """ INNER JOIN tradeData y ON y.lastDate = a.TransDate AND y.StockID = a.StockID """
    command += """
    WHERE 
     (IFNULL(b.forestPredict, 0) + IFNULL(b.xgboostPredict, 0) + IFNULL(d.forestPredict, 0) + IFNULL(d.xgboostPredict, 0) +  
      IFNULL(e.forestPredict, 0) + IFNULL(e.xgboostPredict, 0) + IFNULL(f.forestPredict, 0) + IFNULL(f.xgboostPredict, 0) +
      IFNULL(c.forestPredict, 0) + IFNULL(c.xgboostPredict, 0) + IFNULL(i.forestPredict, 0) + IFNULL(i.xgboostPredict, 0)) >= 1
    """
    return command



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
# Fetch data from the database
def get_from_db(command):
    df = pd.read_sql(command, engine)
    filename = f'{sav_path}{ai_save}_{data_src}_{period}.sav'
    return df, filename

# # Preprocess data
# def preprocess_data(df):
#     df.drop(columns=['PredictDate', 'futureDate', 'stockid'], inplace=True)
#     df.fillna(df.median(), inplace=True)
#     X = df.drop(columns=['grade'])
#     y = df['grade']
#     return X, y
# 資料預處理函數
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

def train_model(X_train_balanced, y_train_balanced):
    param_grid = {
        'n_estimators': [100, 200, 300],  # 保持原範圍
        'max_depth': [3, 6],              # 適度減少範圍
        'learning_rate': [0.01, 0.1, 0.3],# 保持原範圍
        'subsample': [0.8, 1.0],          # 適度減少範圍
        'colsample_bytree': [0.8, 1.0],   # 適度減少範圍
        'scale_pos_weight': [1, 10, 100]  # 保持原範圍
    }

    xgb = XGBClassifier(random_state=42, eval_metric='logloss')
    grid_search = GridSearchCV(estimator=xgb, param_grid=param_grid, scoring='f1', cv=4, verbose=1, n_jobs=-1)  # 適度減少 cv 到 4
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

# # Preprocess data
# def preprocess_data(df):
#     df.drop(columns=['PredictDate', 'futureDate', 'stockid'], inplace=True)
#     df.fillna(df.median(), inplace=True)
#     X = df.drop(columns=['grade'])
#     y = df['grade']
#     return X, y

# # Balance the dataset using SMOTE
# def balance_dataset(X_train, y_train):
#     n_neighbors = min(5, len(X_train) - 1)
#     smote = SMOTE(k_neighbors=n_neighbors, random_state=random_seed)
#     X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)
#     return X_train_balanced, y_train_balanced

# # Train the XGBoost model with GridSearchCV
# def train_model(X_train_balanced, y_train_balanced):
#     param_grid = {
#         'n_estimators': [100, 200, 300],
#         'max_depth': [3, 6, 9],
#         'learning_rate': [0.01, 0.1, 0.3],
#         'subsample': [0.6, 0.8, 1.0],
#         'colsample_bytree': [0.6, 0.8, 1.0],
#         'scale_pos_weight': [1, 10, 100]  # Adjust for imbalance
#     }



#     xgb = XGBClassifier(random_state=random_seed, eval_metric='logloss')
#     grid_search = GridSearchCV(estimator=xgb, param_grid=param_grid, scoring='f1', cv=5, verbose=1, n_jobs=-1)
#     grid_search.fit(X_train_balanced, y_train_balanced)

#     print("Best parameters found:", grid_search.best_params_)
#     print("Best F1 score:", grid_search.best_score_)
    
#     return grid_search.best_estimator_

# # Evaluate the model and determine the best threshold
# def evaluate_model(model, X_test, y_test):
#     y_prob_test = model.predict_proba(X_test)[:, 1]
#     precision, recall, thresholds = precision_recall_curve(y_test, y_prob_test)
#     best_f1, best_threshold = 0, 0

#     for threshold in thresholds:
#         y_pred_test = (y_prob_test >= threshold).astype(int)
#         report = classification_report(y_test, y_pred_test, zero_division=0, output_dict=True)
#         f1 = report['1']['f1-score']
#         if f1 > best_f1:
#             best_f1, best_threshold = f1, threshold

#     print(f"Best threshold: {best_threshold}, Best F1-Score: {best_f1}")

#     y_pred_adjusted = (y_prob_test >= best_threshold).astype(int)
#     conf_matrix_adjusted = confusion_matrix(y_test, y_pred_adjusted)
    
#     print("Confusion Matrix with best threshold:")
#     print(conf_matrix_adjusted)
#     print("Classification Report with best threshold:")
#     print(classification_report(y_test, y_pred_adjusted))

#     return best_threshold, conf_matrix_adjusted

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

# 主函數
# trainType = a : dppan >= 1.2
# trainType = b : dppan < 1.2 and dppan >= 0.8
# trainType = c : dppan < 0.8
# Example usage in main function
def main(datatype, ifShowFeature):
    ex_dataType = datatype
    print(f'\n\n*****  processing train/ xgboost/{ex_dataType} \n\n')

    command = fetch_sql(datatype)
    df_all, filename = get_from_db(command)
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
    save_model(model, f'.\{sav_path}{ex_dataType}_xgboost_model.pkl')

    # Insert results into the database
    insert_results_to_db(conf_matrix_adjusted, best_threshold, command, ex_dataType)

if __name__ == "__main__":
    main('ai', 0)
    main('ai2d', 0)
    main('aiGdn', 0)
    # main('aiGdn2', 0)
 