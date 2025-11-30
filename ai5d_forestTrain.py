from sqlalchemy import create_engine, text
import warnings
import pickle
import pymysql
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
from sklearn.model_selection import train_test_split
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import RandomizedSearchCV
from sklearn.metrics import classification_report, roc_auc_score, roc_curve, confusion_matrix, precision_recall_curve
from collections import Counter
import sys
from scipy.stats import randint

# 設定隨機種子以保證實驗結果的可重現性
random_seed = 123
savPath = ''

# MySQL 連接設定
db_settings = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "db": "sst",
    "charset": "utf8"
}

# 建立與 MySQL 的連接
def get_sql_connection():
    try:
        conn = pymysql.connect(**db_settings)
        return conn
    except Exception as ex:
        print(f"Error connecting to the database: {ex}")
        return None

# 建立 SQLAlchemy 引擎
engine = create_engine(f"mysql+pymysql://{db_settings['user']}:{db_settings['password']}@{db_settings['host']}/{db_settings['db']}")

# 從資料庫中讀取資料
def get_from_db(command):
    conn = get_sql_connection()
    if conn is None:
        raise ConnectionError("Failed to connect to the database.")
    df = pd.read_sql(command, conn)
    conn.close()
    return df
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

# 資料分割函數
def split_data(X, y, train_ratio=0.8):
    # 計算訓練資料的數量
    train_size = int(len(X) * train_ratio)
    
    # 分割資料集
    X_train = X.iloc[:train_size]
    X_test = X.iloc[train_size:]
    y_train = y.iloc[:train_size]
    y_test = y.iloc[train_size:]
    
    return X_train, X_test, y_train, y_test

# 資料平衡處理函數
def balance_data(X_train, y_train, random_seed=42):
    # Drop non-numeric columns
    X_train = X_train.select_dtypes(include=[np.number])
    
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
    param_dist = {
        'n_estimators': randint(100, 200),  # Reduced range
        'max_depth': randint(3, 7),         # Reduced range
        'min_samples_split': randint(2, 6), # Reduced range
        'min_samples_leaf': randint(1, 3),  # Reduced range
        'bootstrap': [True, False]
    }
    # Create a RandomForestClassifier
    clf = RandomForestClassifier()
    # Use RandomizedSearchCV with fewer iterations
    random_search = RandomizedSearchCV(clf, param_distributions=param_dist, n_iter=50, cv=3, verbose=1, n_jobs=-1)
    # Fit the model
    random_search.fit(X_train_balanced, y_train_balanced)
    return random_search.best_estimator_

# 模型評估與閾值調整
def evaluate_model(model, X_test, y_test):
    y_prob_test = model.predict_proba(X_test)[:, 1]
    precision, recall, thresholds = precision_recall_curve(y_test, y_prob_test)
    best_f1 = 0
    best_threshold = 0
    for threshold in thresholds:
        y_pred_test = (y_prob_test >= threshold).astype(int)
        report = classification_report(y_test, y_pred_test, zero_division=0, output_dict=True)
        f1 = report['1']['f1-score']
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = threshold
    return best_threshold, (y_prob_test >= best_threshold).astype(int)


# 保存模型
def save_model(model, filename):
    with open(filename, 'wb') as file:
        pickle.dump(model, file)

# 將結果插入資料庫
def insert_results_to_db(conf_matrix, best_threshold, sql_str, datatype):
    conf_matrix_str = str(conf_matrix.tolist())  # Convert confusion matrix to string
    sql = text("""
        INSERT INTO `ai_params` (`stockDate`, `forestMatrix`, `forestthreshold`, `sqlstr`, `datatype`)
        VALUES (CURRENT_DATE, :conf_matrix_str, :best_threshold, :sql_str, :datatype)
        ON DUPLICATE KEY UPDATE `forestMatrix` = :conf_matrix_str, `forestthreshold` = :best_threshold, `sqlstr` = :sql_str, `datatype` = :datatype;
    """)
    with engine.connect() as connection:
        connection.execute(sql, {
            'conf_matrix_str': conf_matrix_str,
            'best_threshold': best_threshold,
            'sql_str': sql_str,
            'datatype': datatype
        })

# 顯示特徵重要性
def display_feature_importance(model, feature_names):
    importances = model.feature_importances_
    indices = np.argsort(importances)[::-1]
    
    print("Feature ranking:")
    for f in range(len(feature_names)):
        print(f"{f + 1}. feature {feature_names[indices[f]]} ({importances[indices[f]]})")
    
    plt.figure()
    plt.title("Feature importances")
    plt.bar(range(len(feature_names)), importances[indices], align="center")
    plt.xticks(range(len(feature_names)), [feature_names[i] for i in indices], rotation=90)
    plt.xlim([-1, len(feature_names)])
    plt.show()

# 移除低重要性特徵
def remove_low_importance_features(model, X_train, threshold=0.001):
    importances = model.feature_importances_
    low_importance_features = [feature for feature, importance in zip(X_train.columns, importances) if importance < threshold]
    print(f"Removing low importance features: {low_importance_features}")
    X_train_reduced = X_train.drop(columns=low_importance_features)
    return X_train_reduced, low_importance_features

# 主函數
# trainType = a : dppan >= 1.2
# trainType = b : dppan < 1.2 and dppan >= 0.8
# trainType = c : dppan < 0.8
def main(datatype, ifShowFeature=0, trainType = 'a'):
    ex_dataType = datatype
    print(f'\n\n*****  processing train/ forest/{ex_dataType} \n\n')
    
    # a 今天， b 今天， c 明天（預測日）， g 昨天， h 前天
    command = fetch_sql(datatype)         
    df_all = get_from_db(command)
    if df_all.empty:
        print(f'\n\n************** ai5d_forestTraining  {datatype} No data retrieved from the database. \n\n')
        return 

    X, y = preprocess_data(df_all, datatype)
    X_train, X_test, y_train, y_test = split_data(X, y)
    X_train_balanced, y_train_balanced = balance_data(X_train, y_train)
    model = train_model(X_train_balanced, y_train_balanced)
    
    if ifShowFeature:
        # 顯示特徵重要性
        feature_names = X_train.columns
        display_feature_importance(model, feature_names)
        
        # 移除低重要性特徵並重新訓練模型
        X_train_reduced, low_importance_features = remove_low_importance_features(model, X_train_balanced)
        X_test_reduced = X_test.drop(columns=low_importance_features)
        model_reduced = train_model(X_train_reduced, y_train_balanced)
        best_threshold, y_pred_adjusted = evaluate_model(model_reduced, X_test_reduced)
    else:
        best_threshold, y_pred_adjusted = evaluate_model(model, X_test, y_test)
    
    # 打印混淆矩陣
    conf_matrix_adjusted = confusion_matrix(y_test, y_pred_adjusted)
    print("Confusion Matrix with best threshold:")
    print(conf_matrix_adjusted)
    print("Classification Report with best threshold:")
    print(classification_report(y_test, y_pred_adjusted))

    # Save the appropriate model
    if ifShowFeature:
        save_model(model_reduced, f'.\{savPath}{ex_dataType}_forest_model.pkl')
    else:
        save_model(model, f'.\{savPath}{ex_dataType}_forest_model.pkl')

    insert_results_to_db(conf_matrix_adjusted, best_threshold, command, ex_dataType)

if __name__ == "__main__":
    main('ai5d', 0) #參考 a1,2,3,4,Gdn2    未來3天 加總 > 12
    main('ai6d', 0) #參考 a1,2,3,4,Gdn2,Gdn 未來3天 加總 > 12
    main('aiontime', 0) #參考 a1,2,3,4,Gdn2,Gdn 未來3天 加總 > 12
    main('aiontime2', 0) #參考 a1,2,3,4,Gdn2,Gdn 未來3天 加總 > 12
    main('aiontimeYch', 0) #參考 a1,2,3,4,Gdn2,Gdn 未來3天 加總 > 12