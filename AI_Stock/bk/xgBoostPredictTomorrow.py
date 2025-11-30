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
    # command = "select a.TransDate, `a`.`StockID` AS `StockID`,`a`.`StockName` AS `StockName`, `PriceRate`(`a`.`OpenPriec`,greatest(`b`.`OpenPriec`,`b`.`StockPrice`)) AS `cd_OpenPriecRate`,`a`.`kShadow` AS `c_kShadow`,`a`.`StockDiffRate` AS `c_StockDiffRate`,`a`.`lastVolRate` AS `c_lastVolRate`,`a`.`avg5VolRate` AS `c_avg5VolRate`,`a`.`boolUpDeviation` AS `c_boolUpDeviation`,`a`.`boolDownDeviation` AS `c_boolDownDeviation`,`a`.`boolKaikouCnt` AS `c_boolKaikouCnt`,`a`.`quanziRate` AS `c_quanziRate`, a.`rongquanRate` as `c_rongquanRate`,((((`a`.`instantMass` + `a`.`instantRise`) + `a`.`messRise`) - `a`.`instantFall`) - `a`.`messFall`) AS `c_instCnt`,`a`.`turnoverRate` AS `c_turnoverRate`, `a`.`turnoverDiff` AS c_turnoverDiff,`PriceRate`(`b`.`OpenPriec`,greatest(`c`.`OpenPriec`,`c`.`StockPrice`)) AS `de_OpenPriecRate`,`b`.`kShadow` AS `d_kShadow`,`b`.`StockDiffRate` AS `d_StockDiffRate`,`b`.`lastVolRate` AS `d_lastVolRate`,`b`.`avg5VolRate` AS `d_avg5VolRate`,`b`.`boolUpDeviation` AS `d_boolUpDeviation`,`b`.`boolDownDeviation` AS `d_boolDownDeviation`,`b`.`boolKaikouCnt` AS `d_boolKaikouCnt`,`b`.`quanziRate` AS `d_quanziRate`, b.rongquanRate as d_rongquanRate,((((`b`.`instantMass` + `b`.`instantRise`) + `b`.`messRise`) - `b`.`instantFall`) - `b`.`messFall`) AS `d_instCnt`,`b`.`turnoverRate` AS `d_turnoverRate`, `b`.`turnoverDiff` AS d_turnoverDiff,`c`.`kShadow` AS `e_kShadow`,`c`.`StockDiffRate` AS `e_StockDiffRate`,`c`.`lastVolRate` AS `e_lastVolRate`,`c`.`avg5VolRate` AS `e_avg5VolRate`,`c`.`boolUpDeviation` AS `e_boolUpDeviation`,`c`.`boolDownDeviation` AS `e_boolDownDeviation`,`c`.`boolKaikouCnt` AS `e_boolKaikouCnt`,`c`.`quanziRate` AS `e_quanziRate`, c.rongquanRate as e_rongquanRate,((((`c`.`instantMass` + `c`.`instantRise`) + `c`.`messRise`) - `c`.`instantFall`) - `c`.`messFall`) AS `e_instCnt`,`c`.`turnoverRate` AS `e_turnoverRate`, `c`.`turnoverDiff` AS e_turnoverDiff, `a`.`xgPredict2d` AS `c_xgPredict2d`,`a`.`xgTrainPredt2d` AS `c_xgTrainPredt2d` from  `tradedata` `a` left join `tradedata` `b` on `b`.`StockID` = `a`.`StockID` and `b`.`TransDate` = `a`.`lastDate`  left join `tradedata` `c` on `c`.`StockID` = `b`.`StockID`  and  `c`.`TransDate` = `b`.`lastDate`  where a.TransDate = '2022-12-08' and  a.`StockPrice` > 0 and b.`StockPrice` > 0 and c.`StockPrice` > 0 "

    command = "SELECT `TransDate`,`StockID`,`StockName`, `bc_OpenPriecRate`, `cd_OpenPriecRate`,`c_StockDiffRate`,`c_kShadow`,`c_lastVolRate`, `c_avg5VolRate` , `c_boolUpDeviation`, `c_boolDownDeviation`,`c_boolKaikouCnt`,`c_quanziRate`,`c_rongquanRate`,`c_instCnt`,`c_turnoverRate`,`c_turnoverDiff`, `de_OpenPriecRate`,`d_StockDiffRate`,`d_kShadow`,`d_lastVolRate`, `d_avg5VolRate` , `d_boolUpDeviation`,`d_boolDownDeviation`,`d_boolKaikouCnt`,`d_quanziRate`,`d_rongquanRate`,`d_instCnt`,`d_turnoverRate`,`d_turnoverDiff`, `e_StockDiffRate`,`e_kShadow`,`e_lastVolRate`, `e_avg5VolRate` , `e_boolUpDeviation`,`e_boolDownDeviation`,`e_boolKaikouCnt`,`e_quanziRate`,`e_rongquanRate`,`e_instCnt`,`e_turnoverRate`,`e_turnoverDiff`, c_TransDate FROM `ai_data_trade` where Length(StockID) = 4 and `TransDate` = '2022-12-08' and a_StockPrice > 0 and b_StockPrice > 0 and c_StockPrice > 0  "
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
    command="update `tradedata` set `xgPredict2d`={0} + {3} where `TransDate`='{1}' and `StockID`='{2}' "
    engine =create_engine('mysql://root:@127.0.0.1:3306/sst?charset=utf8')
    #engine = sqlalchemy.create_engine('mssql+pymssql://root:@localhost:3306/sst')
    for index, row in df.iterrows():
        with engine.begin() as conn:
            conn.execute(command.format(row[0], row['TransDate'], row['StockID'], prd_param))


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

#,'c_instCnt','d_instCnt','e_instCnt',
#'c_quanziRate','c_rongquanRate','c_turnoverRate','c_turnoverDiff',
#'d_quanziRate','d_rongquanRate','d_turnoverRate','d_turnoverDiff',
#'e_quanziRate','e_rongquanRate','e_turnoverRate','e_turnoverDiff',
#'c_boolKaikouCnt','e_boolKaikouCnt','d_boolKaikouCnt'
]]
print()
print(future_X.isnull().sum())
print()
y_pred = model.predict(future_X)

process_prd_result(df_all, y_pred, 0)
