import warnings
import pickle
import pymysql
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
from sklearn.model_selection import train_test_split
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GridSearchCV
from sklearn.metrics import classification_report, roc_auc_score, roc_curve, confusion_matrix, precision_recall_curve
from sqlalchemy import create_engine, text
from collections import Counter

# 設定隨機種子以保證實驗結果的可重現性
random_seed = 123
savPath = ''
ai_sav = 'frst'
dataSrc = 's60'
period = '2d'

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
        print(ex)

# 建立 SQLAlchemy 引擎
engine = create_engine(f"mysql+pymysql://{db_settings['user']}:{db_settings['password']}@{db_settings['host']}/{db_settings['db']}")

# 從資料庫中讀取資料
def get_from_db(command, start_date, end_date):
    conn = get_sql_connection()
    df = pd.read_sql(command, conn)
    return df

# 資料預處理函數
def preprocess_data(df):
    # 移除不需要的欄位
    df = df.drop(columns=['PredictDate', 'futureDate', 'stockid'])
    # 處理遺漏值
    df.fillna(df.median(), inplace=True)
    return df

# 資料分割函數
def split_data(df):
    X = df.drop(columns=['grade'])  # 特徵
    y = df['grade']  # 標籤
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    return X_train, X_test, y_train, y_test

# 資料平衡處理函數
def balance_data(X_train, y_train):
    n_neighbors = min(5, len(X_train) - 1)
    smote = SMOTE(k_neighbors=n_neighbors, random_state=random_seed)
    X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)
    return X_train_balanced, y_train_balanced

# 訓練模型並進行參數調優
def train_model(X_train_balanced, y_train_balanced):
    param_grid = {
        'n_estimators': [100, 200, 300],
        'max_depth': [3, 6, 9],
        'min_samples_split': [2, 5, 10],
        'min_samples_leaf': [1, 2, 4],
        'bootstrap': [True, False]
    }
    # 設置類別權重
    rf = RandomForestClassifier(random_state=random_seed, class_weight={0: 0.1, 1: 0.9})
    grid_search = GridSearchCV(estimator=rf, param_grid=param_grid, scoring='f1', cv=5, verbose=1, n_jobs=-1)
    grid_search.fit(X_train_balanced, y_train_balanced)
    return grid_search.best_estimator_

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
        
# 主函數
def main(datatype):
    print(f'\n\n*****  processing train/ {ai_sav}/ {dataSrc}/ {period} \n\n')
    command = """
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
    
    df_all = get_from_db(command, '2022-7-1', '2022-12-6')
    df_all = preprocess_data(df_all)
    X_train, X_test, y_train, y_test = split_data(df_all)
    X_train_balanced, y_train_balanced = balance_data(X_train, y_train)
    model = train_model(X_train_balanced, y_train_balanced)
    best_threshold, y_pred_adjusted = evaluate_model(model, X_test, y_test)
    
    # 打印混淆矩陣
    conf_matrix_adjusted = confusion_matrix(y_test, y_pred_adjusted)
    print("Confusion Matrix with best threshold:")
    print(conf_matrix_adjusted)
    print("Classification Report with best threshold:")
    print(classification_report(y_test, y_pred_adjusted))

    save_model(model, f'{savPath}{datatype}_forest_model.pkl')
    insert_results_to_db(conf_matrix_adjusted, best_threshold, command, datatype)

if __name__ == "__main__":
    main('deviation')