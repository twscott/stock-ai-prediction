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
# forest_trade_2d.sav,  forest_trade_ontime.sav, forest_s60_2d.sav, forest_s60_ontime.sav

period = sys.argv[2]  #2d or ontime
ai_sav = sys.argv[4]  #frst, xg, nural
dataSrc = sys.argv[1]  #trade or s60
opDate = sys.argv[3]  # ontime date
stockId = sys.argv[5]  # 要預測的股號
savPath = sys.argv[6] 
filename=''

print('\n\n***** processing predict/ ' + ai_sav + '/ ' +  dataSrc +  '/ ' + period +  '/ ' + opDate  + '\n\n')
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
    # if period=='2d' and  dataSrc=='trade':
        #command = "SELECT * from ai_prdc_trade_2d where PredictDate = '{0}' and StockID = {1}   "
    command = "SELECT * from ai_prdc_" + dataSrc + '_' + period + " where StockID = {1} order by `PredictDate` desc limit 1"
    # elif period=='ontime' and  dataSrc=='trade':
    #     command = "SELECT * from ai_prdc_trade_ontime where StockID = {1}   "
    # elif period=='2d' and  dataSrc=='s60':
    #     command = "SELECT * from ai_prdc_s60_2d where StockID = {1}   "
    # elif period=='ontime' and  dataSrc=='s60':
    #     command = "SELECT * from ai_prdc_s60_ontime where StockID = {1}   "
    # #filename = 'forest_trade_2d.sav'
    filename = savPath +  ai_sav + '_' +  dataSrc + '_' + period +  '.sav'
       
    df = pd.read_sql(command.format(opDate, stockId), conn) 
    PredictDate = str(df.iloc[0]['PredictDate'])
    return df,filename,PredictDate

     

#Merge Predict result
def process_prd_result(df_all, y_pred, prd_param=0):
    y_test = pd.DataFrame(df_all)
    y_pred2 = pd.DataFrame(y_pred)
    df = pd.concat([y_test, pd.DataFrame(y_pred)], axis=1)
    # df.to_csv("compare.csv")
    #conn=get_sql_Connection()
    pymysql.install_as_MySQLdb()
  
    ##fieldScore = ai_sav + '_Score_' + dataSrc + "_" + period
    fieldPrd = ai_sav + dataSrc +'Prd'+period   #frstS60Prd2d
    command="insert into ai_predict (stockDate, StockID, " + fieldPrd + ") values('{0}', '{1}' , {2}) ON DUPLICATE KEY update " + fieldPrd + "={2}"
        
    engine =create_engine('mysql://root:@127.0.0.1:3306/sst?charset=utf8')
    #engine = sqlalchemy.create_engine('mssql+pymssql://root:@localhost:3306/sst')
    for index, row in df.iterrows():
        with engine.begin() as conn:
                try:
                    print("\n\n@@@@@ predict result: " + str(prd_param))
                    conn.execute(command.format(opDate, stockId,str(prd_param)))
                except Exception as ex:
                    print(ex)


df_all, filename, opDate = get_from_db('2022-7-1', '2022-11-23')    
display(df_all.head())

# 確認訓練資料的筆數與項目數
print(df_all.shape)
print()
print(df_all.isnull().sum())

#Prediction
df_all2 = df_all.copy()
# 取出模型
model = pickle.load(open(filename, 'rb'))
if dataSrc=='trade' and period=='2d': #收盤後預測兩天后
    x = df_all2[[
                 'c_StockDiffRate','cd_juamoKong','c_kShadow','c_lastVolRate', 'c_avg5VolRate' , 'c_boolUpDeviation', 'c_boolDownDeviation', 'd_StockDiffRate','de_juamoKong','d_kShadow','d_lastVolRate', 'd_avg5VolRate' , 'd_boolUpDeviation','d_boolDownDeviation', 'e_StockDiffRate','ef_juamoKong', 'e_kShadow','e_lastVolRate', 'e_avg5VolRate' ,'e_boolUpDeviation','e_boolDownDeviation','c_instCnt','d_instCnt','e_instCnt','c_quanziRate','c_rongquanRate','c_turnoverRate','c_turnoverDiff','d_quanziRate','d_rongquanRate','d_turnoverRate','d_turnoverDiff','e_quanziRate','e_rongquanRate','e_turnoverRate','e_turnoverDiff','c_boolKaikouCnt','e_boolKaikouCnt','d_boolKaikouCnt','c_kd_k','c_kd_d','d_kd_k','d_kd_d','e_kd_k','e_kd_d' 
    #'c_instCnt','d_instCnt','e_instCnt','c_avg5VolRate' ,'d_avg5VolRate' ,'e_avg5VolRate' ,
    #'c_quanziRate','c_rongquanRate','c_turnoverRate','c_turnoverDiff',
    #'d_quanziRate','d_rongquanRate','d_turnoverRate','d_turnoverDiff',
    #'e_quanziRate','e_rongquanRate','e_turnoverRate','e_turnoverDiff',
    #'c_boolKaikouCnt','e_boolKaikouCnt','d_boolKaikouCnt'
    ]]
elif dataSrc=='trade' and period=='ontime': #盤中預測今天收盤
    x = df_all2[[
               'bc_juamoKong', 'c_StockDiffRate','cd_juamoKong','c_kShadow','c_lastVolRate', 'c_avg5VolRate' , 'c_boolUpDeviation', 'c_boolDownDeviation', 'd_StockDiffRate','de_juamoKong','d_kShadow','d_lastVolRate', 'd_avg5VolRate' , 'd_boolUpDeviation','d_boolDownDeviation', 'e_StockDiffRate','ef_juamoKong', 'e_kShadow','e_lastVolRate', 'e_avg5VolRate' ,'e_boolUpDeviation','e_boolDownDeviation','c_instCnt','d_instCnt','e_instCnt','c_quanziRate','c_rongquanRate','c_turnoverRate','c_turnoverDiff','d_quanziRate','d_rongquanRate','d_turnoverRate','d_turnoverDiff','e_quanziRate','e_rongquanRate','e_turnoverRate','e_turnoverDiff','c_boolKaikouCnt','e_boolKaikouCnt','d_boolKaikouCnt','c_kd_k','c_kd_d','d_kd_k','d_kd_d','e_kd_k','e_kd_d' 
    #'c_instCnt','d_instCnt','e_instCnt','c_avg5VolRate' ,'d_avg5VolRate' ,'e_avg5VolRate' ,
    #'c_quanziRate','c_rongquanRate','c_turnoverRate','c_turnoverDiff',
    #'d_quanziRate','d_rongquanRate','d_turnoverRate','d_turnoverDiff',
    #'e_quanziRate','e_rongquanRate','e_turnoverRate','e_turnoverDiff',
    #'c_boolKaikouCnt','e_boolKaikouCnt','d_boolKaikouCnt'
    ]]    
elif dataSrc=='s60' and period=='2d': #收盤後預測兩天后 
    x = df_all2[[
            'c_StockDiffRate','cd_juamoKong','c_kShadow','c_MV5VolRate', 'c_HighRate' , 'c_LowRate', 'd_StockDiffRate','de_juamoKong','d_kShadow','d_MV5VolRate', 'd_HighRate' , 'd_LowRate', 'e_StockDiffRate','ef_juamoKong','e_kShadow','e_MV5VolRate', 'e_HighRate' , 'e_LowRate','c_kd_k','c_kd_d','d_kd_k','d_kd_d','e_kd_k','e_kd_d' 
    ]]   
elif dataSrc=='s60' and period=='ontime': #盤中預測今天收盤
    x = df_all2[[
            'bc_juamoKong', 'c_StockDiffRate','cd_juamoKong','c_kShadow','c_MV5VolRate', 'c_HighRate' , 'c_LowRate', 'd_StockDiffRate','de_juamoKong','d_kShadow','d_MV5VolRate', 'd_HighRate' , 'd_LowRate', 'e_StockDiffRate','ef_juamoKong','e_kShadow','e_MV5VolRate', 'e_HighRate' , 'e_LowRate','c_kd_k','c_kd_d','d_kd_k','d_kd_d','e_kd_k','e_kd_d' 
    ]]  

print()
print(x.isnull().sum())
print()
y_pred = model.predict(x)

process_prd_result(df_all, y_pred, 0)
