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
import json

# Settings
data_src = 's60'
period = '2d'
sav_path = ''
ai_save = 'xgb'
filename = f'{sav_path}xgboost_trade_ontime.sav'
random_seed = 123
command = ''
# Database settings
db_settings = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "db": "sst",
    "charset": "utf8"
}
def fetch_sql(datatype='ai5d'):
    if(datatype=='ai5d'): #用本日所有正負 ai2 前 datytype 的 xg, fr 挑選
        command = f"""
            SELECT a.`StockID`, a.`stockDate`, if(c_HR >= 9, 1, 0) grade , 
            IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
            IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
            IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
            IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
            IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
            
            IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
            IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
            
            priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
            priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
            if(h.EPS is null, 0,1 ) , h.turnoverRate 
            FROM `ai_predict` a 
            LEFT JOIN ai_predict c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' 
            LEFT JOIN ai_predict d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' 
            LEFT JOIN ai_predict e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' 
            LEFT JOIN ai_predict f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' 
            LEFT JOIN ai_predict_ontime f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' 
            
            LEFT JOIN ai_predict g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' 
            LEFT JOIN ai_predict k ON a.`AI_ID`=k.`AI_ID` AND g.dataType = 'ych' 
            INNER JOIN ai5days b ON a.stockid = b.stockid AND a.stockDate = b.stockDate 
            Inner Join tradeData h on h.stockid = a.stockid and h.transDate = a.stockDate 
            WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'ych') 
            ORDER BY a.stockDate, a.stockid      
        """
    elif(datatype=='ai6d'): #用本日所有正負 ai2 前 datytype 的 xg, fr 挑選
        command = f"""
                SELECT a.`StockID`, a.`stockDate`,  if(c_HR>= 9, 1, 0) grade , 
                IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
                IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
                IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
                IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
                IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
            
                IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
                IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
                
                priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
                priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
                if(h.EPS is null, 0,1 ) , h.turnoverRate , b.d0 , 
                (i.vol/i.Mv5) mv5R,  (i.vol/i.Mv14) mv14R,  (i.vol/i.Mv35) mv35R 
                
                FROM `ai_predict` a 
                LEFT JOIN ai_predict c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict >= 0.75
                LEFT JOIN ai_predict d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict >= 0.75
                LEFT JOIN ai_predict e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict >= 0.75
                LEFT JOIN ai_predict f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict >= 0.75
                LEFT JOIN ai_predict_ontime f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' 
            
                LEFT JOIN ai_predict g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict >= 0.75 
                LEFT JOIN ai_predict k ON a.`AI_ID`=k.`AI_ID` AND g.dataType = 'ych' and k.xgboostPredict >= 0.75 
                INNER JOIN ai5days b ON a.stockid = b.stockid AND a.stockDate = b.stockDate 
                Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.d0Date 
                inner join stock60days i on i.stockid = a.stockid and i.stockDate = b.d0Date 
                WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'aiGdn', 'ych') 
                ORDER BY a.stockDate, a.stockid;      
            """
    elif(datatype=='aiontime'): #用本日所有正 ai2 前 datytype 的 xg, fr 挑選
        command = f"""
                SELECT a.`StockID`, a.`stockDate`,  if(c_HR>= 9, 1, 0) grade , 
                IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
                IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
                IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
                IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
                IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
            
                IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
                IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
                
                priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
                priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
                if(h.EPS is null, 0,1 ) , h.turnoverRate , b.d0 , 
                (i.vol/i.Mv5) mv5R,  (i.vol/i.Mv14) mv14R,  (i.vol/i.Mv35) mv35R 
                
                FROM `ai_predict` a 
                LEFT JOIN ai_predict c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict + c.forestPredict >= 1.2
                LEFT JOIN ai_predict d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict + d.forestPredict >= 1.2
                LEFT JOIN ai_predict e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict + e.forestPredict >= 1.2
                LEFT JOIN ai_predict f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict + f.forestPredict >= 1.2
                LEFT JOIN ai_predict_ontime f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' 
            
                LEFT JOIN ai_predict g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict + g.forestPredict >= 1.2
                LEFT JOIN ai_predict k ON a.`AI_ID`=k.`AI_ID` AND k.dataType = 'ych' and k.xgboostPredict + k.forestPredict >= 1.2
                INNER JOIN ai5days b ON a.stockid = b.stockid AND a.stockDate = b.stockDate 
                Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.d0Date 
                inner join stock60days i on i.stockid = a.stockid and i.stockDate = b.d0Date 
                WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'aiGdn', 'ych') 
                ORDER BY a.stockDate, a.stockid;   
    """
    elif(datatype=='aiontime2'): # 本日 正 dataType 種類 >= 3 種
        command = f"""
	            SELECT a.`StockID`, a.`stockDate`,  if(c_HR>= 9, 1, 0) grade , 
                IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
                IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
                IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
                IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
                IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
            
                IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
                IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
                
                priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
                priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
                if(h.EPS is null, 0,1 ) , h.turnoverRate , b.d0 , 
                (i.vol/i.Mv5) mv5R,  (i.vol/i.Mv14) mv14R,  (i.vol/i.Mv35) mv35R 
                
                FROM `ai_predict` a 
                LEFT JOIN ai_predict c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict + c.forestPredict >= 1
                LEFT JOIN ai_predict d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict + d.forestPredict >= 1
                LEFT JOIN ai_predict e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict + e.forestPredict >= 1
                LEFT JOIN ai_predict f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict + f.forestPredict >= 1
                LEFT JOIN ai_predict_ontime f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' 
            
                LEFT JOIN ai_predict g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict + g.forestPredict >= 1 
                LEFT JOIN ai_predict k ON a.`AI_ID`=k.`AI_ID` AND k.dataType = 'ych' and k.xgboostPredict + k.forestPredict >= 1 
                INNER JOIN ai5days b ON a.stockid = b.stockid AND a.stockDate = b.stockDate 
                Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.d0Date 
                inner join stock60days i on i.stockid = a.stockid and i.stockDate = b.d0Date 
                WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'aiGdn', 'ych') 
                ORDER BY a.stockDate, a.stockid;   
    """     
    elif(datatype=='aiontimeYch'): # 本日 正 dataType 種類 >= 3 種
        command = f"""
	            SELECT a.`StockID`, a.`stockDate`,  if(c_HR>= 9, 1, 0) grade , 
                IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
                IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
                IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
                IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
                IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
            
                IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
                IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
                
                priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
                priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
                if(h.EPS is null, 0,1 ) , h.turnoverRate , b.d0 , 
                (i.vol/i.Mv5) mv5R,  (i.vol/i.Mv14) mv14R,  (i.vol/i.Mv35) mv35R 
                
                FROM `ai_predict` a 
                LEFT JOIN ai_predict c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict + c.forestPredict >= 1
                LEFT JOIN ai_predict d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict + d.forestPredict >= 1
                LEFT JOIN ai_predict e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict + e.forestPredict >= 1
                LEFT JOIN ai_predict f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict + f.forestPredict >= 1
                LEFT JOIN ai_predict_ontime f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' 
            
                LEFT JOIN ai_predict g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict + g.forestPredict >= 1 
                Inner JOIN ai_predict k ON a.`AI_ID`=k.`AI_ID` AND k.dataType = 'ych' 
                INNER JOIN ai5days b ON a.stockid = b.stockid AND a.stockDate = b.stockDate 
                Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.d0Date 
                inner join stock60days i on i.stockid = a.stockid and i.stockDate = b.d0Date 
                WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'aiGdn', 'ych') 
                ORDER BY a.stockDate, a.stockid;   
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
def get_from_db(command):
    conn = get_sql_connection()
    if conn is None:
        raise ConnectionError("Failed to connect to the database.")
    df = pd.read_sql(command, conn)
    conn.close()
    return df

# 資料預處理函數
def preprocess_data(df, datatype):
    try:
        # 根據日期升序排序資料
        df = df.sort_values(by='stockDate')
        
        # Drop non-numeric columns that should not be used for training
        df = df.drop(columns=['StockID', 'stockDate'])
        
        # Fill missing values only for numeric columns
        numeric_cols = df.select_dtypes(include=['number']).columns
        if(datatype=='aiontime'):
            df[numeric_cols] = df[numeric_cols].fillna(0)
        else:
            df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].median())
        
        # Ensure all columns are of the correct type
        df = df.infer_objects(copy=False)
        
        # Separate features and target
        X = df.drop(columns=['grade'])
        y = df['grade']
        
        return X, y
    except Exception as e:
        print(f"Error during preprocessing: {e}")
        # Identify and print non-numeric columns causing the issue
        for column in df.columns:
            if df[column].dtype == 'object':
                print(f"Non-numeric column found: {column}")
                print(df[column].head(10))  # Print the first 10 values for inspection
        raise

def split_data(X, y, train_ratio=0.8):
    # 計算訓練資料的數量
    train_size = int(len(X) * train_ratio)
    
    # 分割資料集
    X_train = X.iloc[:train_size]
    X_test = X.iloc[train_size:]
    y_train = y.iloc[:train_size]
    y_test = y.iloc[train_size:]
    
    return X_train, X_test, y_train, y_test

# Balance the dataset using SMOTE
def balance_dataset(X_train, y_train, random_seed=42):
    n_samples = len(X_train)
    if n_samples < 2:
        # If there are fewer than 2 samples, return the original data
        return X_train, y_train
    
    # Ensure n_neighbors is less than or equal to the number of samples in the minority class
    n_neighbors = min(5, n_samples - 1)
    smote = SMOTE(k_neighbors=n_neighbors, random_state=random_seed)
    try:
        X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)
    except ValueError as e:
        print(f"SMOTE error: {e}")
        return X_train, y_train
    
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

#     # Convert confusion matrix to JSON format
#     conf_matrix_json = json.dumps(conf_matrix_adjusted.tolist())
#     print("Confusion Matrix in JSON format:")
#     print(conf_matrix_json)

#     return best_threshold, conf_matrix_json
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

    # Convert confusion matrix to JSON format
    conf_matrix_json = json.dumps(conf_matrix_adjusted.tolist())
    print("Confusion Matrix in JSON format:")
    print(conf_matrix_json)
    return best_threshold, conf_matrix_json


# Save the model
def save_model(model, filename):
    with open(filename, 'wb') as file:
        pickle.dump(model, file)

def insert_results_to_db(conf_matrix, best_threshold, command, datatype):
    # Ensure conf_matrix is a NumPy array
    if not isinstance(conf_matrix, np.ndarray):
        conf_matrix = np.array(conf_matrix)
    
    # Convert the confusion matrix to a string with the desired format
    conf_matrix_str = str(conf_matrix.tolist())

    sql_insert = text("""
        INSERT INTO `ai_params` (`stockDate`, `xgMatrix`, `xgthreshold`, `sqlstr`, `datatype`) 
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
    df_all = get_from_db(command)
    if df_all.empty:
        print(f'\n\n************** ai5d_xgboostTraining  {datatype} No data retrieved from the database. \n\n')
        return    
    X, y = preprocess_data(df_all, datatype)

    # Split dataset
    X_train, X_test, y_train, y_test = split_data(X, y, train_ratio=0.8)
    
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
    main('ai5d', 0) #參考 a1,2,3,4,Gdn2    未來3天 加總 > 12
    main('ai6d', 0) #參考 a1,2,3,4,Gdn2,Gdn 未來3天 加總 > 12
    main('aiontime', 0) #參考 a1,2,3,4,Gdn2,Gdn 未來3天 加總 > 12
    main('aiontime2', 0) #參考 a1,2,3,4,Gdn2,Gdn 未來3天 加總 > 12
    main('aiontimeYch', 0) #參考 a1,2,3,4,Gdn2,Gdn 未來3天 加總 > 12