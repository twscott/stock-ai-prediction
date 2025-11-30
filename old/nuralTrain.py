import warnings
import pickle
import pymysql
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
import tensorflow as tf
from sklearn.model_selection import train_test_split
from imblearn.over_sampling import SMOTE
from sklearn.metrics import classification_report, confusion_matrix, precision_recall_curve
from sqlalchemy import create_engine, text
from collections import Counter

# 設定資料來源、期間、及儲存路徑
dataSrc = 's60'  # 'trade' 或 's60'
period = '2d'    # '2d' 或 'ontime'
savPath = 'F:\\scott_home\\MyStock\\pythonTool\\'
ai_sav = 'neural_network'
filename = savPath + 'neural_network_trade_ontime.sav'
command = """
    SELECT b.transDate PredictDate, d.transDate futureDate, b.stockid, ai_grade3(c.StockPrice, b.stockPrice) grade,
           a.`maxPAR` s0maxPAR, a.`maxAmt` s0maxAmt, a.posAmtCnt s0pAmt, a.negAmtCnt s0nAmt, a.paRatePosCnt s0pAmt2,
           a.paRateNegCnt s0nAmt2, f.`maxPAR` s1maxPAR, f.`maxAmt` s1maxAmt, f.posAmtCnt s1pAmt, f.negAmtCnt s1nAmt,
           f.paRatePosCnt s1pAmt2, f.paRateNegCnt s1nAmt2,
           (a.`panVol50CntPos` * 3 + a.`panVol50CntNeg` - a.`panVol5CntPos` * 3 - a.`panVol5CntNeg`) S0zhujin,
           (f.`panVol50CntPos` * 3 + f.`panVol50CntNeg` - f.`panVol5CntPos` * 3 - f.`panVol5CntNeg`) S1zhujin , 
           PriceRate(b.OpenPriec, b.lastPrice) S0OenpRrice, PriceRate(g.OpenPriec, g.lastPrice) S1PriceRate , 
           g.accLastVolRate slop20, g.accBoolRate slop60, 
           PriceRate(g.HPrice - g.StockPrice , g.StockPrice) HRate, PriceRate(g.StockPrice - g.LPrice, g.StockPrice) LRate, 
           priceRate(g.StockPrice, g.MA5) guai5 , priceRate(g.StockPrice, g.MA10) guai10, g.kShadow, g.lastVolRate, g.avg5VolRate,
           RFR(b.instantRise,b.messRise,b.instantFall,b.messFall) s0RFR ,RFR(g.instantRise,g.messRise,g.instantFall,g.messFall) s1RFR 
    FROM `alertlist` a
    INNER JOIN tradeData b ON a.stockid = b.stockid AND a.alertDate = b.TransDate
    INNER JOIN tradeData c ON a.stockid = c.stockid AND a.alertDate = c.lastDate
    INNER JOIN tradeData d ON a.stockid = d.stockid AND c.TransDate = d.lastDate
    INNER JOIN alertList f ON f.stockid = a.stockid AND f.alertDate = b.lastDate
    INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate
    WHERE priceRate(g.StockPrice, g.MA5) <= 3
      AND priceRate(g.StockPrice, g.MA10) <= 3
      AND g.StockDiffRate <= 1.8
      AND PriceRate(b.OpenPriec, b.lastPrice) >= 1
    ORDER BY PredictDate
    """

print(f'\n\n*****  processing train/ {ai_sav}/ {dataSrc}/ {period} \n\n')

# 設定圖形顯示的字體及大小
plt.rcParams["font.size"] = 14
plt.rcParams['font.family'] = 'Taipei Sans TC Beta'
plt.rcParams["font.sans-serif"] = "mingliu"  # 繪圖中文字型
plt.rcParams["axes.unicode_minus"] = False

# 設定隨機種子以保證實驗結果的可重現性
random_seed = 123
tf.random.set_seed(random_seed)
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
def get_from_db(start_date, end_date):
    conn = get_sql_connection()
    df = pd.read_sql(command, conn)
    filename = f'{savPath}{ai_sav}_{dataSrc}_{period}.sav'
    return df, filename

# 載入資料
df_all, filename = get_from_db('2022-7-1', '2022-12-6')

# 移除不需要的欄位
df_all = df_all.drop(columns=['PredictDate', 'futureDate', 'stockid'])

# 處理遺漏值
df_all.fillna(df_all.median(), inplace=True)

# 分離特徵與標籤
X = df_all.drop(columns=['grade'])  # 特徵
y = df_all['grade']  # 標籤

# 將資料集分割為訓練集和測試集
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 使用 SMOTE 進行資料平衡
n_neighbors = min(5, len(X_train) - 1)
smote = SMOTE(k_neighbors=n_neighbors, random_state=random_seed)
X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)

# 打印原始和重採樣後的類別分佈
print("Original class distribution:", Counter(y_train))
print("Resampled class distribution:", Counter(y_train_balanced))

# 定義神經網絡模型
model = tf.keras.Sequential([
    tf.keras.layers.Dense(128, activation='relu', input_shape=(X_train_balanced.shape[1],)),
    tf.keras.layers.Dropout(0.2),
    tf.keras.layers.Dense(64, activation='relu'),
    tf.keras.layers.Dropout(0.2),
    tf.keras.layers.Dense(1, activation='sigmoid')
])

# 編譯模型
model.compile(optimizer='adam', loss='binary_crossentropy', metrics=['accuracy'])

# 訓練模型
history = model.fit(X_train_balanced, y_train_balanced, epochs=50, batch_size=32, validation_split=0.2, verbose=1)

# 在測試集上進行預測
y_prob_test = model.predict(X_test).flatten()

# 計算精度-召回曲線
precision, recall, thresholds = precision_recall_curve(y_test, y_prob_test)

# 初始化最佳 F1 分數和最佳閾值
best_f1 = 0
best_threshold = 0

# 遍歷所有閾值，找到最佳閾值
for threshold in thresholds:
    y_pred_test = (y_prob_test >= threshold).astype(int)
    report = classification_report(y_test, y_pred_test, zero_division=0, output_dict=True)
    f1 = report['1']['f1-score']
    if f1 > best_f1:
        best_f1 = f1
        best_threshold = threshold
    print(f"Threshold: {threshold}")
    print("Classification Report:")
    print(classification_report(y_test, y_pred_test, zero_division=0))
    print("Confusion Matrix:")
    print(confusion_matrix(y_test, y_pred_test))

print(f"最佳閾值: {best_threshold}，最佳 F1-Score: {best_f1}")

# 調整閾值
y_pred_adjusted = (y_prob_test >= best_threshold).astype(int)

# 計算混淆矩陣
conf_matrix_adjusted = confusion_matrix(y_test, y_pred_adjusted)

# 打印混淆矩陣
print("Confusion Matrix with best threshold:")
print(conf_matrix_adjusted)

# 打印分類報告
print("Classification Report with best threshold:")
print(classification_report(y_test, y_pred_adjusted))

# 保存訓練好的模型
model_filename = f'{savPath}neural_network_model.h5'
model.save(model_filename)

# 將結果插入資料庫
conf_matrix_str = np.array2string(conf_matrix_adjusted)
sql = text("""
    INSERT INTO `ai_params` (`stockDate`, `nuralMatrix`, `nuralthreshold`, `sqlstr`) 
    VALUES (CURRENT_DATE, :conf_matrix_str, :best_threshold, :sql_str) 
    ON DUPLICATE KEY UPDATE `nuralMatrix` = :conf_matrix_str, `nuralthreshold` = :best_threshold, `sqlstr` = :sql_str;
""")

# 執行 SQL 語句
with engine.connect() as connection:
    connection.execute(sql.params(conf_matrix_str=conf_matrix_str, best_threshold=best_threshold, sql_str=command))
