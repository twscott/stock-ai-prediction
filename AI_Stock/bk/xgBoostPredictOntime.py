import pymysql
import pandas as pd
from sklearn.datasets import load_iris
import xgboost as xgb
from xgboost import plot_importance
from matplotlib import pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import pickle
from IPython.display import display
import sqlalchemy
from sqlalchemy import create_engine


# 儲存模型
filename = 'xgBoost_AI.sav' 
def get_sql_Connection():
    db_settings = {
        "host": "127.0.0.1",
        "port": 3306,
        "user": "root",
        "password": "",
        "db": "sst",
        "charset": "utf8"
    }
    try:
        # 建立Connection物件
        conn = pymysql.connect(**db_settings)
        return conn
    except Exception as ex:
        print(ex)

def get_from_db(startDate, endDate):
    conn=get_sql_Connection()
    command = "SELECT * FROM `ai_data_1_ontime`"
    df = pd.read_sql(command.format(startDate, endDate), conn)
    return df

#Merge Predict result
def process_prd_result(df_all, y_pred, prd_param=0):
    y_test = pd.DataFrame(df_all)
    y_pred2 = pd.DataFrame(y_pred)
    df = pd.concat([y_test, pd.DataFrame(y_pred)], axis=1)
    # df.to_csv("compare.csv")
    #conn=get_sql_Connection()
    pymysql.install_as_MySQLdb()
    command="update `tradedata` set `xgPredict`={0} + {3} where `TransDate`='{1}' and `StockID`='{2}' "
    engine =create_engine('mysql://root:@127.0.0.1:3306/sst?charset=utf8')
    #engine = sqlalchemy.create_engine('mssql+pymssql://root:@localhost:3306/sst')
    for index, row in df.iterrows():
        with engine.begin() as conn:
            conn.execute(command.format(row[0], row['c_TransDate'], row['StockID'], prd_param))


df_all = get_from_db('2022-7-1', '2022-11-23')    
display(df_all.head())

# 確認訓練資料的筆數與項目數
print(df_all.shape)
print()
print(df_all.isnull().sum())

#Prediction
df_all2 = df_all.copy()
# 取出模型
model = pickle.load(open(filename, 'rb'))
future_X = df_all2[['cd_OpenPriecRate','c_StockDiffRate','c_kShadow','c_lastVolRate', 'c_avg5VolRate' , 'c_boolUpDeviation','c_boolDownDeviation', 'de_OpenPriecRate','d_StockDiffRate','d_kShadow','d_lastVolRate', 'd_avg5VolRate' , 'd_boolUpDeviation','d_boolDownDeviation', 'e_kShadow','e_lastVolRate', 'e_avg5VolRate' , 'e_boolUpDeviation','e_boolDownDeviation'
#'c_quanziRate','c_turnoverRate','d_quanziRate','d_turnoverRate','e_quanziRate','e_turnoverRate'
#'c_instCnt','d_instCnt','e_instCnt','c_boolKaikouCnt','e_boolKaikouCnt','d_boolKaikouCnt'
]]
print()
print(future_X.isnull().sum())
print()
y_pred = model.predict(future_X)

process_prd_result(df_all, y_pred, 0)
