import pymysql
import pandas as pd
from sklearn.datasets import load_iris
from matplotlib import font_manager as fm
from matplotlib import pyplot as plt
from sklearn.model_selection import train_test_split

from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import pickle
from IPython.display import display
import sqlalchemy
from sqlalchemy import create_engine
import sys

dataSrc = sys.argv[1]  #trade or s60
oppo = sys.argv[2]  #histo or ontime
#opType = sys.argv[3]  # train or pred
opDate = sys.argv[3]  # ontime date
filename=''
# 儲存模型
 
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
    if dataSrc=='trade' and oppo=='histo' :
        command = "SELECT `TransDate`,`StockID`,`StockName`, `ab_OpenPriecRate`,`b_StockDiffRate`, `bc_OpenPriecRate`, `b_kShadow`,`b_lastVolRate`, `b_avg5VolRate` , `b_boolUpDeviation`,`b_boolDownDeviation`, `c_StockDiffRate`,`cd_OpenPriecRate`,`c_kShadow`,`c_lastVolRate`, `c_avg5VolRate` , `c_boolUpDeviation`, `c_boolDownDeviation`, `d_StockDiffRate`,`de_OpenPriecRate`,`d_kShadow`,`d_lastVolRate`, `d_avg5VolRate` , `d_boolUpDeviation`,`d_boolDownDeviation`, `e_StockDiffRate`,`e_kShadow`,`e_lastVolRate`, `e_avg5VolRate` ,`e_boolUpDeviation`,`e_boolDownDeviation`,`c_instCnt`,`d_instCnt`,`e_instCnt`,`c_quanziRate`,`c_rongquanRate`,`c_turnoverRate`,`c_turnoverDiff`,`d_quanziRate`,`d_rongquanRate`,`d_turnoverRate`,`d_turnoverDiff`,`e_quanziRate`,`e_rongquanRate`,`e_turnoverRate`,`e_turnoverDiff`,`c_boolKaikouCnt`,`e_boolKaikouCnt`,`d_boolKaikouCnt` FROM `ai_data_trade` where Length(StockID) = 4 and `TransDate` = '{0}' and `TransDate` <= CURRENT_DATE and a_StockPrice > 0 and b_StockPrice > 0 and c_StockPrice > 0  "
        filename = 'xg_trade_2d.sav'
    elif dataSrc=='trade' and oppo=='ontime' :
        command = "SELECT `TransDate`,`StockID`,`StockName`, `ab_OpenPriecRate`,`b_StockDiffRate`, `bc_OpenPriecRate`, `b_kShadow`,`b_lastVolRate`, `b_avg5VolRate` , `b_boolUpDeviation`,`b_boolDownDeviation`, `c_StockDiffRate`,`cd_OpenPriecRate`,`c_kShadow`,`c_lastVolRate`, `c_avg5VolRate` , `c_boolUpDeviation`, `c_boolDownDeviation`, `d_StockDiffRate`,`de_OpenPriecRate`,`d_kShadow`,`d_lastVolRate`, `d_avg5VolRate` , `d_boolUpDeviation`,`d_boolDownDeviation`, `e_StockDiffRate`,`e_kShadow`,`e_lastVolRate`, `e_avg5VolRate` ,`e_boolUpDeviation`,`e_boolDownDeviation`,`c_instCnt`,`d_instCnt`,`e_instCnt`,`c_quanziRate`,`c_rongquanRate`,`c_turnoverRate`,`c_turnoverDiff`,`d_quanziRate`,`d_rongquanRate`,`d_turnoverRate`,`d_turnoverDiff`,`e_quanziRate`,`e_rongquanRate`,`e_turnoverRate`,`e_turnoverDiff`,`c_boolKaikouCnt`,`e_boolKaikouCnt`,`d_boolKaikouCnt` FROM `ai_trade_ontime` where Length(StockID) = 4  and a_StockPrice > 0 and b_StockPrice > 0 and c_StockPrice > 0  "
        filename = 'xg_trade_ontime.sav'
    elif dataSrc=='s60' and oppo=='histo' :
        command = "SELECT `StockDate`,`StockID`, `c_StockDiffRate`,`cd_juamoKong`,`c_kShadow`,`c_MV5VolRate`, `c_HighRate` , `c_LowRate`, `d_StockDiffRate`,`de_juamoKong`,`d_kShadow`,`d_MV5VolRate`, `d_HighRate` , `d_LowRate`, `e_StockDiffRate`,`ef_juamoKong`,`e_kShadow`,`e_MV5VolRate`, `e_HighRate` , `e_LowRate` FROM `ai_data_s60` where Length(StockID) = 4 and `TransDate` = '{0}' and a_EndPrice > 0 and b_EndPrice > 0 and c_EndPrice > 0  "
        filename = 'xg_s60_2d.sav'
    else:
        command = "SELECT `StockDate`,`StockID`, `ab_juamoKong`, `b_StockDiffRate`, `bc_juamoKong`, `b_kShadow`,`b_MV5VolRate` , `b_HighRate`,`b_LowRate`, `c_StockDiffRate`,`cd_juamoKong`,`c_kShadow`,`c_MV5VolRate`, `c_HighRate` , `c_LowRate`, `d_StockDiffRate`,`de_juamoKong`,`d_kShadow`,`d_MV5VolRate`, `d_HighRate` , `d_LowRate`, `e_StockDiffRate`,`ef_juamoKong`,`e_kShadow`,`e_MV5VolRate`, `e_HighRate` , `e_LowRate` FROM `ai_s60_ontime` where Length(StockID) = 4 and a_EndPrice > 0 and b_EndPrice > 0 and c_EndPrice > 0 "
        filename = 'xg_s60_ontime.sav'

    df = pd.read_sql(command.format(startDate, endDate), conn)
    return df,filename

#Merge Predict result
def process_prd_result(df_all, y_pred, prd_param=0):
    y_test = pd.DataFrame(df_all)
    y_pred2 = pd.DataFrame(y_pred)
    df = pd.concat([y_test, pd.DataFrame(y_pred)], axis=1)
    # df.to_csv("compare.csv")
    #conn=get_sql_Connection()
    pymysql.install_as_MySQLdb()
    if dataSrc=='trade' and oppo=='histo' :
        command="update `tradedata` set `xgPredict2d`={0}  where `TransDate`='{1}' and `StockID`='{2}' "
    elif dataSrc=='trade' and oppo=='ontime' :
        command="update `tradedata` set `xgOntimePredict`={0}  where `TransDate`='{1}' and `StockID`='{2}' "
    elif dataSrc=='s60' and oppo=='histo' :
        command="update `tradedata` set `s60XgPrd2d`={0}  where `TransDate`='{1}' and `StockID`='{2}' "
    elif dataSrc=='s60' and oppo=='ontime' :
        command="update `tradedata` set `s60XgPrdOntime`={0}  where `TransDate`='{1}' and `StockID`='{2}' "
        
    engine =create_engine('mysql://root:@127.0.0.1:3306/sst?charset=utf8')
    #engine = sqlalchemy.create_engine('mssql+pymssql://root:@localhost:3306/sst')
    for index, row in df.iterrows():
        with engine.begin() as conn:
                try:
                    conn.execute(command.format(row[0], row['StockDate'], row['StockID'], prd_param))
                except Exception as ex:
                    print(ex)


df_all, filename = get_from_db('2022-7-1', '2022-11-23')    
display(df_all.head())

# 確認訓練資料的筆數與項目數
print(df_all.shape)
print()
print(df_all.isnull().sum())

#Prediction
df_all2 = df_all.copy()
# 取出模型
model = pickle.load(open(filename, 'rb'))
if dataSrc=='trade' and oppo=='histo' :
    x = df_all2[[
                'b_StockDiffRate', 'bc_OpenPriecRate', 'b_kShadow','b_lastVolRate', 'b_avg5VolRate' , 'b_boolUpDeviation','b_boolDownDeviation',  
                'c_StockDiffRate','cd_OpenPriecRate','c_kShadow','c_lastVolRate',  'c_boolUpDeviation', 'c_boolDownDeviation', 
                'd_StockDiffRate','de_OpenPriecRate','d_kShadow','d_lastVolRate',  'd_boolUpDeviation','d_boolDownDeviation',
                'e_StockDiffRate','e_kShadow','e_lastVolRate',  'e_boolUpDeviation','e_boolDownDeviation'
    #'c_instCnt','d_instCnt','e_instCnt','c_avg5VolRate' ,'d_avg5VolRate' ,'e_avg5VolRate' ,
    #'c_quanziRate','c_rongquanRate','c_turnoverRate','c_turnoverDiff',
    #'d_quanziRate','d_rongquanRate','d_turnoverRate','d_turnoverDiff',
    #'e_quanziRate','e_rongquanRate','e_turnoverRate','e_turnoverDiff',
    #'c_boolKaikouCnt','e_boolKaikouCnt','d_boolKaikouCnt'
    ]]
if dataSrc=='trade' and oppo=='ontime' :
    x = df_all2[['ab_OpenPriecRate',
                'b_StockDiffRate', 'bc_OpenPriecRate', 'b_kShadow','b_lastVolRate', 'b_avg5VolRate' , 'b_boolUpDeviation','b_boolDownDeviation',  
                'c_StockDiffRate','cd_OpenPriecRate','c_kShadow','c_lastVolRate',  'c_boolUpDeviation', 'c_boolDownDeviation', 
                'd_StockDiffRate','de_OpenPriecRate','d_kShadow','d_lastVolRate',  'd_boolUpDeviation','d_boolDownDeviation',
                'e_StockDiffRate','e_kShadow','e_lastVolRate',  'e_boolUpDeviation','e_boolDownDeviation'
    ]]    
elif dataSrc=='s60' and oppo=='histo' :
    x = df_all2[['b_StockDiffRate', 'bc_OpenPriecRate', 'b_kShadow','b_lastVolRate', 'b_avg5VolRate' , 'b_boolUpDeviation','b_boolDownDeviation', 'c_StockDiffRate','cd_OpenPriecRate','c_kShadow','c_lastVolRate', 'c_avg5VolRate' , 'c_boolUpDeviation', 'c_boolDownDeviation', 'd_StockDiffRate','de_OpenPriecRate','d_kShadow','d_lastVolRate', 'd_avg5VolRate' , 'd_boolUpDeviation','d_boolDownDeviation', 'e_StockDiffRate','e_kShadow','e_lastVolRate', 'e_avg5VolRate' ,'e_boolUpDeviation','e_boolDownDeviation','c_instCnt','d_instCnt','e_instCnt','c_quanziRate','c_rongquanRate','c_turnoverRate','c_turnoverDiff','d_quanziRate','d_rongquanRate','d_turnoverRate','d_turnoverDiff','e_quanziRate','e_rongquanRate','e_turnoverRate','e_turnoverDiff','c_boolKaikouCnt','e_boolKaikouCnt','d_boolKaikouCnt'
    #,'c_instCnt','d_instCnt','e_instCnt',
    #'c_quanziRate','c_rongquanRate','c_turnoverRate','c_turnoverDiff',
    #'d_quanziRate','d_rongquanRate','d_turnoverRate','d_turnoverDiff',
    #'e_quanziRate','e_rongquanRate','e_turnoverRate','e_turnoverDiff',
    #'c_boolKaikouCnt','e_boolKaikouCnt','d_boolKaikouCnt'    
    ]]   
else:
    x = df_all2[['ab_juamoKong', 'b_StockDiffRate', 'bc_juamoKong', 'b_kShadow','b_MV5VolRate' , 'b_HighRate','b_LowRate', 'c_StockDiffRate','cd_juamoKong','c_kShadow','c_MV5VolRate', 'c_HighRate' , 'c_LowRate', 'd_StockDiffRate','de_juamoKong','d_kShadow','d_MV5VolRate', 'd_HighRate' , 'd_LowRate', 'e_StockDiffRate','ef_juamoKong','e_kShadow','e_MV5VolRate', 'e_HighRate' , 'e_LowRate'
    ]]   

print()
print(x.isnull().sum())
print()
y_pred = model.predict(x)

process_prd_result(df_all, y_pred, 0)
