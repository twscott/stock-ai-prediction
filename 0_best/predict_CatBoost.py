import pandas as pd
import pymysql
import pickle
from sqlalchemy import create_engine
import time

# 資料庫連接配置
db_config = {
        "host": "127.0.0.1",
        "port": 3306,
        "user": "root",
        "password": "",
        "db": "sst",
        "charset": "utf8"
		}

# SQL 查詢語句
query = """
SELECT b.stockid, a.`maxPAR` s0maxPAR, a.`maxAmt` s0maxAmt, a.posAmtCnt s0pAmt, a.negAmtCnt s0nAmt, a.paRatePosCnt s0pAmt2, a.paRateNegCnt s0nAmt2, f.`maxPAR` s1maxPAR, f.`maxAmt` s1maxAmt, f.posAmtCnt s1pAmt, f.negAmtCnt s1nAmt, f.paRatePosCnt s1pAmt2, f.paRateNegCnt s1nAmt2, (a.`panVol50CntPos` * 3 + a.`panVol50CntNeg` - a.`panVol5CntPos` * 3 - a.`panVol5CntNeg`) S0zhujin, (f.`panVol50CntPos` * 3 + f.`panVol50CntNeg` - f.`panVol5CntPos` * 3 - f.`panVol5CntNeg`) S1zhujin FROM `alertlist` a INNER JOIN tradeData b ON a.stockid = b.stockid AND a.alertDate = b.TransDate INNER JOIN alertList f ON f.stockid = a.stockid AND f.alertDate = b.lastDate INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate WHERE a.alertDate = CURRENT_DATE and priceRate(g.StockPrice, g.MA5) <= 1 AND priceRate(g.StockPrice, g.MA10) <= 1 AND g.StockDiffRate < 1 AND PriceRate(b.OpenPriec, b.lastPrice) >= 2
"""

# 加載保存的模型
with open('best_model.pkl', 'rb') as file:
    model = pickle.load(file)

# 假設你有一個最佳閾值
best_threshold = 0.9893438865334688  # 這是你之前找到的最佳閾值

# 無限循環，每 10 分鐘執行一次
while True:
    # 連接資料庫並提取數據
    connection = pymysql.connect(**db_config)
    df = pd.read_sql(query, connection)
    connection.close()

    # 分離特徵與標籤（如果有標籤）
    X_new = df.drop(columns=['PredictDate', 'futureDate', 'stockid', 'grade'])  # 特徵

    # 使用加載的模型進行預測
    y_prob_new = model.predict_proba(X_new)[:, 1]

    # 根據最佳閾值進行分類
    y_pred_new = (y_prob_new >= best_threshold).astype(int)

    # 將預測結果添加到 DataFrame
    df['predicted_grade'] = y_pred_new

    # 將結果存儲回資料庫
    engine = create_engine(f"mysql+pymysql://{db_config['user']}:{db_config['password']}@{db_config['host']}/{db_config['database']}")
    df.to_sql('predicted_results', engine, if_exists='replace', index=False)

    print("Predictions have been saved to the database.")

    # 等待 10 分鐘
    time.sleep(600)