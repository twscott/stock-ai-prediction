import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense
from sklearn.model_selection import train_test_split
from imblearn.over_sampling import SMOTE
from sklearn.metrics import classification_report, confusion_matrix, precision_recall_curve
from sqlalchemy.sql import text
import pandas as pd
import numpy as np
import pymysql
from sqlalchemy import create_engine
import matplotlib.pyplot as plt
from kerastuner.tuners import RandomSearch
from sqlalchemy.sql import text

# 随机种子保证可重复性
random_seed = 123
savPath = ''
dataSrc = 's60'

# MySQL 连接设置
db_settings = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "db": "sst",
    "charset": "utf8"
}

# 建立与 MySQL 的连接
def get_sql_connection():
    try:
        conn = pymysql.connect(**db_settings)
        return conn
    except Exception as ex:
        print(f"Error connecting to the database: {ex}")
        return None

# SQLAlchemy 引擎
engine = create_engine(f"mysql+pymysql://{db_settings['user']}:{db_settings['password']}@{db_settings['host']}/{db_settings['db']}")

# 从数据库中读取数据
def get_from_db(command, start_date, end_date):
    conn = get_sql_connection()
    if conn is None:
        raise ConnectionError("Failed to connect to the database.")
    df = pd.read_sql(command, conn)
    return df

# 数据预处理函数
def preprocess_data(df):
    df = df.drop(columns=['PredictDate', 'futureDate', 'stockid'])
    df.fillna(df.median(), inplace=True)
    return df

# 数据分割函数
def split_data(df):
    X = df.drop(columns=['grade'])
    y = df['grade']
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    return X_train, X_test, y_train, y_test

# 数据平衡处理函数
from imblearn.over_sampling import SMOTE

def balance_data(X, y):
    smote = SMOTE()
    X_resampled, y_resampled = smote.fit_resample(X, y)
    return X_resampled, y_resampled

# 构建并训练深度学习模型
def train_deep_learning_model(X_train_balanced, y_train_balanced, input_dim):
    model = Sequential()
    model.add(Dense(64, input_dim=input_dim, activation='relu'))
    model.add(Dense(32, activation='relu'))
    model.add(Dense(1, activation='sigmoid'))

    model.compile(loss='binary_crossentropy',
                  optimizer='adam',
                  metrics=['accuracy'])

    model.fit(X_train_balanced, y_train_balanced, epochs=50, batch_size=32, validation_split=0.2)
    return model

from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, Input, Dropout
from tensorflow.keras.regularizers import l1_l2
from kerastuner import HyperParameters

def build_model(hp):
    model = Sequential()
    model.add(Input(shape=(input_dim,)))
    
    # 第一層 Dense 層，帶有 L1 和 L2 正則化
    model.add(Dense(
        units=hp.Int('units', min_value=32, max_value=512, step=32),
        activation='relu',
        kernel_regularizer=l1_l2(l1=0.01, l2=0.01)
    ))
    
    # 添加 Dropout 層
    model.add(Dropout(rate=hp.Float('dropout_rate', min_value=0.1, max_value=0.5, step=0.1)))
    
    # 第二層 Dense 層，帶有 L1 和 L2 正則化
    model.add(Dense(
        units=hp.Int('units', min_value=32, max_value=512, step=32),
        activation='relu',
        kernel_regularizer=l1_l2(l1=0.01, l2=0.01)
    ))
    
    # 添加 Dropout 層
    model.add(Dropout(rate=hp.Float('dropout_rate', min_value=0.1, max_value=0.5, step=0.1)))
    
    # 輸出層
    model.add(Dense(1, activation='sigmoid'))
    
    model.compile(optimizer='adam',
                  loss='binary_crossentropy',
                  metrics=['accuracy'])
    
    return model

# 模型评估与阈值调整
def evaluate_model(model, X_test, y_test):
    y_prob_test = model.predict(X_test)
    thresholds = [i * 0.05 for i in range(1, 20)]  # 更細的閾值範圍
    best_f1 = 0
    best_threshold = 0.5
    for threshold in thresholds:
        y_pred_test = (y_prob_test >= threshold).astype(int)
        report = classification_report(y_test, y_pred_test, zero_division=0, output_dict=True)
        f1 = report['1']['f1-score']
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = threshold
    return best_threshold, (y_prob_test >= best_threshold).astype(int)

# 保存模型
import os
import shutil
from keras_tuner.tuners import RandomSearch
from sqlalchemy.sql import text
from tensorflow.keras.models import save_model as keras_save_model
from sklearn.metrics import classification_report, confusion_matrix
from imblearn.over_sampling import SMOTE
from tensorflow.keras.callbacks import EarlyStopping

def save_model(model, filename):
    keras_save_model(model, f"{filename}.keras")

def insert_results_to_db(conf_matrix, best_threshold, sql_str, datatype):
    conf_matrix_str = str(conf_matrix.tolist())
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

def evaluate_model(model, X_test, y_test):
    y_prob_test = model.predict(X_test)
    thresholds = [i * 0.05 for i in range(1, 20)]  # 更細的閾值範圍
    best_f1 = 0
    best_threshold = 0.5
    for threshold in thresholds:
        y_pred_test = (y_prob_test >= threshold).astype(int)
        report = classification_report(y_test, y_pred_test, zero_division=0, output_dict=True)
        f1 = report['1']['f1-score']
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = threshold
    return best_threshold, (y_prob_test >= best_threshold).astype(int)

def balance_data(X, y):
    smote = SMOTE()
    X_resampled, y_resampled = smote.fit_resample(X, y)
    return X_resampled, y_resampled

def main(datatype):
    print(f'\n\n*****  processing train/ deep learning/{datatype} \n\n')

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
        PriceRate(g.OpenPriec, g.lastPrice) S1PriceRate,
        priceRate(h.StockPrice, h.MA5) hMa5, priceRate(h.StockPrice, h.MA10) hMa10,
        priceRate(g.MA5, g.MA10) gMa5_10, priceRate(h.MA5, h.MA10) hMa5_10  ,
        g.LowHigh5 s0MA, h.LowHigh5 s1MA, 
        `crossedLines`(`g`.`StockPrice`,`g`.`lastPrice`,`g`.`MA5`,`g`.`MA10`,`g`.`MA20`) gCrossedLines, 
        `crossedLines`(`h`.`StockPrice`,`h`.`lastPrice`,`h`.`MA5`,`h`.`MA10`,`h`.`MA20`) hCrossedLines,
        g.`EndShadow5` gEndShadow5 , h.`EndShadow5` hEndShadow5 
         FROM tradeData b 
         inner join `alertlist` a on a.`alertDate` = b.TransDate and a.stockid = b.stockid 
         inner join tradeData c on c.lastDate = b.transDate and a.stockid = c.stockid 
         INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate
         INNER JOIN tradeData h ON h.stockid = a.stockid AND h.TransDate = g.lastDate
         where 
         (a.maxAmt >= 2.5 ) and ( a.maxPAR >= 8)  
         and PriceRate(g.StockPrice, g.MA5) <= 2  
         and g.stockDiffRate <= 1  
         and b.stocktype <> '興櫃'  
    """
    
    df_all = get_from_db(command, '2022-7-1', '2022-12-6')
    if df_all is None:
        raise ValueError("Failed to retrieve data from the database.")
    
    df_all = preprocess_data(df_all)
    X_train, X_test, y_train, y_test = split_data(df_all)
    X_train_balanced, y_train_balanced = balance_data(X_train, y_train)
    
    global input_dim
    input_dim = int(X_train_balanced.shape[1])  # 確保 input_dim 是整數類型
    
    # 清除舊的超參數調整結果
    tuner_dir = 'my_dir/helloworld'
    if os.path.exists(tuner_dir):
        shutil.rmtree(tuner_dir)
    
    # 使用 Keras Tuner 進行超參數調整
    tuner = RandomSearch(
        build_model,
        objective='val_accuracy',
        max_trials=5,
        executions_per_trial=3,
        directory='my_dir',
        project_name='helloworld'
    )
    
    # 添加 Early Stopping 回調
    early_stopping = EarlyStopping(monitor='val_loss', patience=5, restore_best_weights=True)
    
    tuner.search(X_train_balanced, y_train_balanced, epochs=50, validation_split=0.2, callbacks=[early_stopping])
    
    # 獲取最佳模型
    best_model = tuner.get_best_models(num_models=1)[0]
    
    best_threshold, y_pred_test = evaluate_model(best_model, X_test, y_test)
    
    conf_matrix = confusion_matrix(y_test, y_pred_test)
    print(f'Confusion Matrix:\n{conf_matrix}')
    
    # 保存模型
    model_filename = f'{savPath}{datatype}_deep_learning_model_{datatype}'
    # model_filename = f'{savPath}{datatype}_forest_model.pkl')
    save_model(best_model, model_filename)
    
    # 将结果插入数据库
    insert_results_to_db(conf_matrix, best_threshold, command, datatype)

# 执行程序
if __name__ == "__main__":
    main("amt")