# 5-1銷售成交預測
import warnings
# 匯入必要的函式庫
import pickle
import pymysql
import pandas as pd
import numpy as np
#import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib import pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
import pickle
import sqlalchemy
from sqlalchemy import create_engine
# 用來顯示資料框的函式
from IPython.display import display




# 調整顯示選項
# NumPy 的浮點數表示精度
np.set_printoptions(suppress=True, precision=4)
# pandas 中的浮點數表示精度
pd.options.display.float_format = '{:.4f}'.format
# 顯示資料框中的所有項目
pd.set_option("display.max_columns",None)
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
    
    # 生成資料框
    new_var = matrix
    cm = pd.DataFrame(new_var, 
        columns=[pred, columns], index=[act, columns])
    return cm

warnings.filterwarnings('ignore')
plt.rcParams["font.sans-serif"] = "mingliu"  # 繪圖中文字型
plt.rcParams["axes.unicode_minus"] = False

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
    command = "SELECT `TransDate`,`StockID`,`StockName`,`grade`, `bc_OpenPriecRate`, `cd_OpenPriecRate`,`c_StockDiffRate`,`c_kShadow`,`c_lastVolRate`, `c_avg5VolRate` , `c_boolUpDeviation`, `c_boolDownDeviation`,`c_boolKaikouCnt`,`c_quanziRate`,`c_rongquanRate`,`c_instCnt`,`c_turnoverRate`,`c_turnoverDiff`, `de_OpenPriecRate`,`d_StockDiffRate`,`d_kShadow`,`d_lastVolRate`, `d_avg5VolRate` , `d_boolUpDeviation`,`d_boolDownDeviation`,`d_boolKaikouCnt`,`d_quanziRate`,`d_rongquanRate`,`d_instCnt`,`d_turnoverRate`,`d_turnoverDiff`, `e_StockDiffRate`,`e_kShadow`,`e_lastVolRate`, `e_avg5VolRate` , `e_boolUpDeviation`,`e_boolDownDeviation`,`e_boolKaikouCnt`,`e_quanziRate`,`e_rongquanRate`,`e_instCnt`,`e_turnoverRate`,`e_turnoverDiff`, c_TransDate FROM `ai_data_1` where Length(StockID) = 4 and `TransDate` >= '{0}' and `TransDate` <= CURRENT_DATE and a_StockPrice > 0 and b_StockPrice > 0 and c_StockPrice > 0  "
    df = pd.read_sql(command.format(startDate, endDate), conn)
    return df

def process_prd_result(df_all, y_test, y_pred, prd_param=0):
    df_all['preds'] = np.hstack([y_test, y_pred])
    pymysql.install_as_MySQLdb()
    command="update `tradedata` set `frstTrainPredt2d`={0}  where `TransDate`='{1}' and `StockID`='{2}' "
    engine =create_engine('mysql://root:@127.0.0.1:3306/sst?charset=utf8')
    #engine = sqlalchemy.create_engine('mssql+pymssql://root:@localhost:3306/sst')
    for index, row in df_all.iterrows():
        with engine.begin() as conn:
            try:
                conn.execute(command.format(row['preds'], row['c_TransDate'], row['StockID'], prd_param))
            except Exception as ex:
                break


# 將 bank-full.csv 載入資料框中
#df_all = pd.read_csv('bank-full.csv', sep=';')
df_all = get_from_db('2022-7-1', '2022-11-23')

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

# 確認結果
display(df_all2.head())

"""##### 預處理 step2"""

# 以 1/0 替換 yes/no

# 用於將二元（yes/no）之值替換成（1/0）的函式
def enc_bin(df, column):
    df[column] = df[column].map(dict(yes=1, no=0)) 
    return df

# 確認結果
display(df_all2.head())

"""##### 預處理 step3"""

# 確認結果
display(df_all2.head())

"""#### 分割資料"""

# 分割輸入資料與標準答案
#x = df_all2.drop('grade', axis=1)
x = df_all2[['cd_OpenPriecRate','c_StockDiffRate','c_kShadow','c_lastVolRate', 'c_avg5VolRate' , 'c_boolUpDeviation','c_boolDownDeviation', 'de_OpenPriecRate','d_StockDiffRate','d_kShadow','d_lastVolRate', 'd_avg5VolRate' , 'd_boolUpDeviation','d_boolDownDeviation', 'e_kShadow','e_lastVolRate', 'e_avg5VolRate' , 'e_boolUpDeviation','e_boolDownDeviation'
#,'c_instCnt','d_instCnt','e_instCnt',
#'c_quanziRate','c_rongquanRate','c_turnoverRate','c_turnoverDiff',
#'d_quanziRate','d_rongquanRate','d_turnoverRate','d_turnoverDiff',
#'e_quanziRate','e_rongquanRate','e_turnoverRate','e_turnoverDiff',
#'c_boolKaikouCnt','e_boolKaikouCnt','d_boolKaikouCnt'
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
model = RandomForestClassifier(random_state=random_seed, criterion='gini')
model.fit(x_train, y_train)
y_pred_train = model.predict(x_train)
y_pred_test = model.predict(x_test)
score = model.score(x_test, y_test)
print(f'score: {score:.4f}  criterion: gini')
print()

process_prd_result(df_all, y_pred_train, y_pred_test, 10)

filename = 'forest_AI.sav'
pickle.dump(model, open(filename, 'wb'))




