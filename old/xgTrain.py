import pymysql
import pandas as pd
import numpy as np
from sklearn.datasets import load_iris
import xgboost as xgb
from xgboost import plot_importance
from matplotlib import pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from IPython.display import display
import pickle
import sqlalchemy
from sqlalchemy import create_engine
import sys

dataSrc = sys.argv[1]  #trade or s60
period = sys.argv[2]  #2d or ontime
prdDate = sys.argv[2] #預測日
savPath = sys.argv[6]
ai_sav='xg'
filename = savPath + 'forest_trade_ontime.sav'

print('\n\nprocessing train/ ' + ai_sav + '/ ' +  dataSrc +  '/ ' + period + '\n\n')
#opType = sys.argv[3]  # train or pred
# 指定圖形的預設字體大小
plt.rcParams["font.size"] = 14
# 指定圖形的預設字型
plt.rcParams['font.family'] = 'Taipei Sans TC Beta'
# 隨機種子
random_seed = 123

# 用於顯示混淆矩陣之函式

def make_cm(matrix, columns):
    # matrix numpy 陣列
    
    # columns 項目名稱列表
    n = len(columns)
    
    # 將 '標準答案' 重複 n 次以生成列表
    act = ['0','1','2','3','4','5','6'] * n
    pred = ['0','1','2','3','4','5','6'] * n
    

plt.rcParams["font.sans-serif"] = "mingliu"  # 繪圖中文字型
plt.rcParams["axes.unicode_minus"] = False
# columns = [
#     #'instCnt', 'c_instCnt', 'StockDiffRate', 'c_StockDiffRate',
#     'ab_OpenPriecRate', 'ac_OpenPriecRate', 'bc_OpenPriecRate', 'kShadow', 'c_kShadow', 'lastVolRate', 'c_lastVolRate', 'avg5VolRate', 'c_avg5VolRate', 'boolUpDeviation', 'c_boolUpDeviation', 'boolDownDeviation', 'c_boolDownDeviation', 'boolKaikouCnt', 'c_boolKaikouCnt', 'quanziRate', 'c_quanziRate', 'turnoverRate', 'c_turnoverRate'
# ]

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

    if dataSrc=='trade' and period=='2d' :
        command = "SELECT PredictDate, futureDate ,`StockID`,`StockName`, ai_grade3(a_StockPrice, c_StockPrice) `grade`, `ab_juamoKong`,`b_StockDiffRate`, `bc_juamoKong`, `b_kShadow`,`b_lastVolRate`, `b_avg5VolRate` , `b_boolUpDeviation`,`b_boolDownDeviation`, `c_StockDiffRate`,`cd_juamoKong`,`c_kShadow`,`c_lastVolRate`, `c_avg5VolRate` , `c_boolUpDeviation`, `c_boolDownDeviation`, `d_StockDiffRate`,`de_juamoKong`,`d_kShadow`,`d_lastVolRate`, `d_avg5VolRate` , `d_boolUpDeviation`,`d_boolDownDeviation`, `e_StockDiffRate`,`ef_juamoKong`,`e_kShadow`,`e_lastVolRate`, `e_avg5VolRate` ,`e_boolUpDeviation`,`e_boolDownDeviation`,`c_instCnt`,`d_instCnt`,`e_instCnt`,`c_quanziRate`,`c_rongquanRate`,`c_turnoverRate`,`c_turnoverDiff`,`d_quanziRate`,`d_rongquanRate`,`d_turnoverRate`,`d_turnoverDiff`,`e_quanziRate`,`e_rongquanRate`,`e_turnoverRate`,`e_turnoverDiff`,`c_boolKaikouCnt`,`e_boolKaikouCnt`,`d_boolKaikouCnt`, b_kd_k,b_kd_d,c_kd_k,c_kd_d,d_kd_k,d_kd_d,e_kd_k,e_kd_d  FROM `ai_data_trade` where Length(StockID) = 4 and `futureDate` >= '{0}' and a_StockPrice > 0 and b_StockPrice > 0 and c_StockPrice > 0 and  c_kd_k <> 0 and d_kd_k<> 0 and e_kd_k <> 0  and stockType='上櫃' "
    elif dataSrc=='trade' and period=='ontime' :
        command = "SELECT PredictDate, futureDate ,StockID, `StockName`, ai_grade3(a_StockPrice, c_StockPrice) `grade`, `ab_juamoKong`,`b_StockDiffRate`, `bc_juamoKong`, `b_kShadow`,`b_lastVolRate`, `b_avg5VolRate` , `b_boolUpDeviation`,`b_boolDownDeviation`, `c_StockDiffRate`,`cd_juamoKong`,`c_kShadow`,`c_lastVolRate`, `c_avg5VolRate` , `c_boolUpDeviation`, `c_boolDownDeviation`, `d_StockDiffRate`,`de_juamoKong`,`d_kShadow`,`d_lastVolRate`, `d_avg5VolRate` , `d_boolUpDeviation`,`d_boolDownDeviation`, `e_StockDiffRate`,ef_juamoKong, `e_kShadow`,`e_lastVolRate`, `e_avg5VolRate` ,`e_boolUpDeviation`,`e_boolDownDeviation`,`c_instCnt`,`d_instCnt`,`e_instCnt`,`c_quanziRate`,`c_rongquanRate`,`c_turnoverRate`,`c_turnoverDiff`,`d_quanziRate`,`d_rongquanRate`,`d_turnoverRate`,`d_turnoverDiff`,`e_quanziRate`,`e_rongquanRate`,`e_turnoverRate`,`e_turnoverDiff`,`c_boolKaikouCnt`,`e_boolKaikouCnt`,`d_boolKaikouCnt`, b_kd_k,b_kd_d,c_kd_k,c_kd_d,d_kd_k,d_kd_d,e_kd_k,e_kd_d   FROM `ai_data_trade` where Length(StockID) = 4 and futureDate >= '{0}' and a_StockPrice > 0 and b_StockPrice > 0  and c_StockPrice > 0 and  c_kd_k <> 0 and d_kd_k<> 0 and e_kd_k <> 0   and stockType='上櫃' "
    elif dataSrc=='s60' and period=='2d' :
        command = "SELECT PredictDate, futureDate ,`StockID`, ai_grade3(`a_EndPrice`, c_EndPrice) `grade`, `c_StockDiffRate`,`cd_juamoKong`,`c_kShadow`,`c_MV5VolRate`, `c_HighRate` , `c_LowRate`, `d_StockDiffRate`,`de_juamoKong`,`d_kShadow`,`d_MV5VolRate`, `d_HighRate` , `d_LowRate`, `e_StockDiffRate`,`ef_juamoKong`,`e_kShadow`,`e_MV5VolRate`, `e_HighRate` , `e_LowRate`, b_kd_k,b_kd_d,c_kd_k,c_kd_d,d_kd_k,d_kd_d,e_kd_k,e_kd_d  FROM `ai_data_s60` where a_EndPrice > 0 and b_EndPrice > 0 and  c_kd_k <> 0 and d_kd_k<> 0 and e_kd_k <> 0  "
        #where Length(StockID) = 4 and `futureDate` >= '{0}' and `a_EndPrice`>0 and `b_EndPrice`>0 and `c_EndPrice`>0 
    else:
        command = "SELECT PredictDate, futureDate ,`StockID`, ai_grade3(`a_EndPrice`, c_EndPrice) `grade`, `ab_juamoKong`, `b_StockDiffRate`, `bc_juamoKong`, `b_kShadow`,`b_MV5VolRate` , `b_HighRate`,`b_LowRate`, `c_StockDiffRate`,`cd_juamoKong`,`c_kShadow`,`c_MV5VolRate`, `c_HighRate` , `c_LowRate`, `d_StockDiffRate`,`de_juamoKong`,`d_kShadow`,`d_MV5VolRate`, `d_HighRate` , `d_LowRate`, `e_StockDiffRate`,`ef_juamoKong`,`e_kShadow`,`e_MV5VolRate`, `e_HighRate` , `e_LowRate`, b_kd_k,b_kd_d,c_kd_k,c_kd_d,d_kd_k,d_kd_d,e_kd_k,e_kd_d  FROM `ai_data_s60` where a_EndPrice > 0 and b_EndPrice > 0 and  c_kd_k <> 0 and d_kd_k <> 0 and e_kd_k <> 0  "
        # FROM `ai_data_s60` where Length(StockID) = 4 and `futureDate` >= '{0}' and `a_EndPrice`>0 and `b_EndPrice`>0 and `c_EndPrice`>0 "
    #,'c_instCnt','d_instCnt','e_instCnt',
    #'c_quanziRate','c_rongquanRate','c_turnoverRate','c_turnoverDiff',
    #'d_quanziRate','d_rongquanRate','d_turnoverRate','d_turnoverDiff',
    #'e_quanziRate','e_rongquanRate','e_turnoverRate','e_turnoverDiff',
    #'c_boolKaikouCnt','e_boolKaikouCnt','d_boolKaikouCnt'
    df = pd.read_sql(command.format(startDate, endDate), conn)
    filename = savPath + ai_sav + '_' + dataSrc + '_' + period + '.sav'
    return df, filename


# 將 bank-full.csv 載入資料框中
#df_all = pd.read_csv('bank-full.csv', sep=';')
df_all,filename = get_from_db('2022-7-1', prdDate)

# 將項目名稱替換成中文
#df_all.columns = columns

"""#### 確認資料"""

# 確認資料框的內容
display(df_all.head())

# 確認訓練資料的筆數與項目數
print(df_all.shape)
print()

# 確認「本次促銷結果」的分佈
print(df_all['grade'].value_counts())
print()

# 銷售成功率
rate = df_all['grade'].value_counts()[2]/len(df_all)
print(f'grade7比率 : {rate:.4f}')

# 確認缺失值
print(df_all.isnull().sum())
df_all = df_all.dropna()
"""### 5.1.5 預處理資料與分割資料

#### 預處理資料

##### 預處理 step 1
"""

# 利用 get_dummies 函式對種類值進行 One-Hot 編碼

# 用於對項目進行 One-Hot 編碼之函式
def enc(df, column):
    df_dummy = pd.get_dummies(df[column], prefix=column)
    df = pd.concat([df.drop([column],axis=1),df_dummy],axis=1)
    return df

df_all2 = df_all.copy()
# df_all2 = enc(df_all2, '職業')

# 確認結果
display(df_all2.head())

"""##### 預處理 step2"""

# 以 1/0 替換 yes/no

# 用於將二元（yes/no）之值替換成（1/0）的函式
def enc_bin(df, column):
    df[column] = df[column].map(dict(yes=1, no=0)) 
    return df

# df_all2 = enc_bin(df_all2, '違約')
#xgTrainPredt2d, xgOntimeTrain, s60XgTrain2d, s60XgTrainOntime
def process_prd_result(score, df_all, y_test, y_pred, prd_param=0):
    # y_test = pd.DataFrame(y_test)
    # y_test['preds'] = y_pred
    # df = pd.merge(df_all,y_test[['preds']],how = 'left',left_index = True, right_index = True)
    df_all['preds'] = np.hstack([y_test, y_pred])
    pymysql.install_as_MySQLdb()
    fieldPrd = ai_sav + dataSrc + 'Train' + period   #frstS60Prd2d
    fieldScore = ai_sav + '_Score_' + dataSrc + "_" + period
    command="insert into ai_predict (stockDate, StockID, " + fieldPrd + ", " + fieldScore + ") values('{1}', '{2}' , {0}, {4}) ON DUPLICATE KEY update " + fieldPrd + "={0}, " +  fieldScore + " = {4}"
    # if dataSrc=='trade' and oppo=='histo' :
    #     command="insert into ai_predict (stockDate, StockID, frstPredict2d, frst_Score_trade_2d  ) values('{1}', '{2}' , {0}, {4}) ON DUPLICATE KEY update `frstPredict2d`={0}, frst_Score_trade_2d = {4}"
    # elif dataSrc=='trade' and oppo=='ontime' :
    #     command="insert into ai_predict (stockDate, StockID, frstOntimeTrain, frst_Score_trade_ontime ) values('{1}', '{2}' , {0}, {4}) ON DUPLICATE KEY update `frstOntimeTrain`={0}, frst_Score_trade_ontime = {4}"
    # elif dataSrc=='s60' and oppo=='histo' :
    #     command="insert into ai_predict (stockDate, StockID, s60FrstTrain2d, frst_Score_s60_2d ) values('{1}', '{2}' , {0}, {4}) ON DUPLICATE KEY update `s60FrstTrain2d`={0}, frst_Score_s60_2d = {4}"
    # elif dataSrc=='s60' and oppo=='ontime' :
    #     command="insert into ai_predict (stockDate, StockID, s60FrstTrainOntime, frst_Score_s60_ontime ) values('{1}', '{2}' , {0}, {4}) ON DUPLICATE KEY update `s60FrstTrainOntime`={0}, frst_Score_s60_ontime = {4}"        
    
    engine =create_engine('mysql://root:@127.0.0.1:3306/sst?charset=utf8')
    #engine = sqlalchemy.create_engine('mssql+pymssql://root:@localhost:3306/sst')
    for index, row in df_all.iterrows():
        with engine.begin() as conn:
            try:
                conn.execute(command.format(row['preds'], row['PredictDate'], row['StockID'], prd_param, score))
            except Exception as ex:
                break
# 確認結果
display(df_all2.head())

# 確認結果
display(df_all2.head())

# 分割輸入資料與標準答案
#x = df_all2.drop('grade', axis=1)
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

print(x[20:25])
y = df_all2['grade'].values

# 分割訓練資料與驗證資料
# 以訓練資料 60%、驗證資料 40% 的比例分割
test_size = 0.4

from sklearn.model_selection import train_test_split
x_train, x_test, y_train, y_test = train_test_split(
  x, y, test_size=test_size, random_state=random_seed,
  stratify=y)

"""### 5.1.6 選擇演算法

#### 選擇演算法
"""
# 將候選演算法建立成列表
from sklearn.ensemble import RandomForestClassifier
#criterions = ['gini']

#for estor in criterions:
model = xgb.XGBClassifier(max_depth=6,learning_rate=0.1,n_estimators=100,silent=True,objective='multi:softmax')
model.fit(x_train, y_train)
y_pred_train = model.predict(x_train)
y_pred_test = model.predict(x_test)
score = model.score(x_test, y_test)
print(f'score: {score:.4f}  criterion: gini')
print()

# process_prd_result(df_all, y_pred_train, y_pred_test, 10)

# pickle.dump(model, open(filename, 'wb'))

process_prd_result(score, df_all, y_pred_train, y_pred_test, 10)

pickle.dump(model, open(filename, 'wb'))
