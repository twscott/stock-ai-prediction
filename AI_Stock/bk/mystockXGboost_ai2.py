# 5-1銷售成交預測
import pickle
import pymysql
import pandas as pd
from sklearn.datasets import load_iris
import xgboost as xgb
from xgboost import plot_importance
from matplotlib import pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

# 將字型新增到 matplotlib
#fm.fontManager.addfont('./TaipeiSansTCBeta-Regular.ttf')

# 用來顯示資料框的函式
from IPython.display import display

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
columns = [
    #'instCnt', 'c_instCnt', 'StockDiffRate', 'c_StockDiffRate',
    'grade','ab_juamoKong','bc_juamoKong','cd_juamoKong','de_juamoKong','b_kShadow','c_kShadow','d_kShadow','e_kShadow','b_lastVolRate','c_lastVolRate','d_lastVolRate','b_HighRate','c_HighRate','d_HighRate','b_LowRate','c_LowRate','d_LowRate','mv5Rate','mv14Rate','mv35Rate','ma5Rate','ma20ate','ma35Ratebc_juamoKong','cd_juamoKong','de_juamoKong','ef_juamoKong','c_StockDiffRate','d_StockDiffRate','e_StockDiffRate','c_kShadow','d_kShadow','e_kShadow','c_VolRate','d_VolRate','e_VolRate','c_HighRate','d_HighRate','e_HighRate','c_LowRate','d_LowRate','e_LowRate','mv5Rate','mv14Rate','mv35Rate','ma5Rate','ma20ate','ma35Rate','c_MV5Diff','d_MV5Diff','e_MV5Diff','c_MV14Diff','d_MV14Diff','e_MV14Diff'
]


def get_from_db(startDate, endDate):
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
    except Exception as ex:
        print(ex)

    # command = "SELECT a.`StockDate`,a.`StockID`, a.`EndPrice`, a.`OpenPriec`, b.`OpenPriec` y_OpenPriec, b.`EndPrice` y_EndPrice,b.`HPrice` y_HPrice, b.`LPrice` y_LPrice, b.`MA5` y_MA5, b.`MA20` y_MA20, b.`Vol` y_Vol,b.`MV5` y_MV5, b.`MV14` y_MV14, b.`MV35` y_MV35 FROM `stock60days` a inner join stock60days b on a.`StockID`=b.`StockID` and b.`StockDate` = a.`lastDate` where b.`MV35` > 0 and a.stockid='1727' "
    command = "SELECT `StockID`,StockDate, grade, `bc_juamoKong`,`cd_juamoKong`,`de_juamoKong`,`ef_juamoKong`,`c_StockDiffRate`,`d_StockDiffRate`,`e_StockDiffRate`,`c_kShadow`,`d_kShadow`,`e_kShadow`,`c_VolRate`,`d_VolRate`,`e_VolRate`,`c_HighRate`,`d_HighRate`,`e_HighRate`,`c_LowRate`,`d_LowRate`,`e_LowRate`,`mv5Rate`,`mv14Rate`,`mv35Rate`,`ma5Rate`,`ma20ate`,`ma35Rate`,`c_MV5Diff`,`d_MV5Diff`,`e_MV5Diff`,`c_MV14Diff`,`d_MV14Diff`,`e_MV14Diff` FROM `ai_data_2`  where  `StockDate` >= '{0}' and `StockDate` <= '{1}' "
    #df = pd.read_sql(command.format(startDate, endDate), conn)
    df = pd.read_sql(command.format(startDate, endDate), conn)
    return df


# 將 bank-full.csv 載入資料框中
#df_all = pd.read_csv('bank-full.csv', sep=';')
df_all = get_from_db('2022-7-1', '2022-11-29')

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
rate = df_all['grade'].value_counts()[6]/len(df_all)
print(f'grade7比率 : {rate:.4f}')

# 確認缺失值
print(df_all.isnull().sum())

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
# df_all2 = enc(df_all2, '婚姻')
# df_all2 = enc(df_all2, '學歷')
# df_all2 = enc(df_all2, '聯絡方式')
# df_all2 = enc(df_all2, '上次促銷結果')

# 確認結果
display(df_all2.head())

"""##### 預處理 step2"""

# 以 1/0 替換 yes/no

# 用於將二元（yes/no）之值替換成（1/0）的函式
def enc_bin(df, column):
    df[column] = df[column].map(dict(yes=1, no=0)) 
    return df

# df_all2 = enc_bin(df_all2, '違約')
# df_all2 = enc_bin(df_all2, '房屋貸款')
# df_all2 = enc_bin(df_all2, '個人信貸')
# df_all2 = enc_bin(df_all2, '本次促銷結果')

# 確認結果
display(df_all2.head())

"""##### 預處理 step3"""

# 將月份名稱 (jan, feb, ...) 替換成 1,2, ...
# month_dict = dict(jan=1, feb=2, mar=3, apr=4, 
#     may=5, jun=6, jul=7, aug=8, sep=9, oct=10, 
#     nov=11, dec=12)

# def enc_month(df, column):
#     df[column] = df[column].map(month_dict)
#     return df

# df_all2 = enc_month(df_all2, '最近一次通話月份')

# 確認結果
display(df_all2.head())

"""#### 分割資料"""

# 分割輸入資料與標準答案
#x = df_all2.drop('grade', axis=1)
x = df_all2[[
#'bc_juamoKong',
'cd_juamoKong','de_juamoKong','ef_juamoKong','c_StockDiffRate','d_StockDiffRate','e_StockDiffRate','c_kShadow','d_kShadow','e_kShadow','c_VolRate','d_VolRate','e_VolRate',#'c_HighRate','d_HighRate','e_HighRate','c_LowRate','d_LowRate','e_LowRate',
'mv5Rate','mv14Rate','mv35Rate','ma5Rate','ma20ate','ma35Rate','c_MV5Diff','d_MV5Diff','e_MV5Diff','c_MV14Diff'
#,'d_MV14Diff','e_MV14Diff'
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
# estimators = [10, 50, 100, 500, 1000]
# for estor in estimators:
#     #xgb.estimators_ = estor
#     model = xgb.XGBClassifier(max_depth=6,learning_rate=0.1,n_estimators=estor,silent=True,objective='multi:softmax')
#     model.fit(x_train, y_train)
#     score = model.score(x_test, y_test)
#     print(f'score: {score:.4f}  estor: {estor}')

# learning_rate = [0.2, 0.1, 0.05, 0.01]
# for learnItem in learning_rate:
#     #xgb.estimators_ = estor
#     model = xgb.XGBClassifier(max_depth=6,learning_rate=learnItem,n_estimators=100,silent=True,objective='multi:softmax')
#     model.fit(x_train, y_train)
#     score = model.score(x_test, y_test)
#     print(f'score: {score:.4f}  learning_rate: {learnItem}')    

model = xgb.XGBClassifier(max_depth=6,learning_rate=0.1,n_estimators=100,silent=True,objective='multi:softmax')
model.fit(x_train,y_train)
 
# 對測試集進行預測
y_pred = model.predict(x_test)
 
#計算準確率
accuracy = accuracy_score(y_test,y_pred)
print('accuracy:%2.f%%'%(accuracy*100))
 
# 顯示重要特徵
plot_importance(model)
plt.show()

print(pd.array(y_test).value_counts())
print()

filename = 'xgBoost.sav'
pickle.dump(model, open(filename, 'wb'))
