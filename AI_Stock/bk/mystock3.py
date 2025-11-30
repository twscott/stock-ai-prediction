# 5-1銷售成交預測
import warnings
warnings.filterwarnings('ignore')

# 匯入必要的函式庫
import pymysql
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

# 將字型新增到 matplotlib
#fm.fontManager.addfont('./TaipeiSansTCBeta-Regular.ttf')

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
columns = [
    #'instCnt', 'c_instCnt', 'StockDiffRate', 'c_StockDiffRate',
    'ab_OpenPriecRate', 'ac_OpenPriecRate', 'bc_OpenPriecRate', 'kShadow', 'c_kShadow', 'lastVolRate', 'c_lastVolRate', 'avg5VolRate', 'c_avg5VolRate', 'boolUpDeviation', 'c_boolUpDeviation', 'boolDownDeviation', 'c_boolDownDeviation', 'boolKaikouCnt', 'c_boolKaikouCnt', 'quanziRate', 'c_quanziRate', 'turnoverRate', 'c_turnoverRate'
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
    command = "SELECT `TransDate`,`StockID`,`StockName`,`grade`,`instCnt`, c_instCnt,`ab_OpenPriecRate`,`ac_OpenPriecRate`, `bc_OpenPriecRate`, `StockDiffRate`,`c_StockDiffRate`,`kShadow`,`c_kShadow`,`lastVolRate`,c_lastVolRate, `avg5VolRate`,c_avg5VolRate , `boolUpDeviation`, c_boolUpDeviation,`boolDownDeviation`, c_boolDownDeviation, `boolKaikouCnt`, c_boolKaikouCnt, `quanziRate`, c_quanziRate, turnoverRate, `c_turnoverRate` FROM `ai_data_1` where  Length(StockID) = 4 and  `TransDate` >= '{0}' and `TransDate` <= '{1}' and a_StockPrice > 0 and b_StockPrice > 0 and c_StockPrice > 0 and a_StockPrice > 0 and b_StockPrice > 0 and c_StockPrice > 0  and quanziRate > 0 and c_quanziRate > 0 and turnoverRate > 0 and c_turnoverRate > 0 and boolUpDeviation !=0 && c_boolUpDeviation != 0 "
    df = pd.read_sql(command.format(startDate, endDate), conn)
    return df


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
x = df_all2[['ab_OpenPriecRate', 'ac_OpenPriecRate', 'bc_OpenPriecRate', 'kShadow', 'c_kShadow', 'lastVolRate', 'c_lastVolRate', 'avg5VolRate', 'c_avg5VolRate', 'boolUpDeviation', 'c_boolUpDeviation', 'boolDownDeviation', 'c_boolDownDeviation', 'boolKaikouCnt', 'c_boolKaikouCnt', 'quanziRate', 'c_quanziRate', 'turnoverRate', 'c_turnoverRate']]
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

# 邏輯斯迴歸（4.3.3）
from sklearn.linear_model import LogisticRegression
algorithm1 = LogisticRegression(random_state=random_seed)

# 決策樹（4.3.6）
from sklearn.tree import DecisionTreeClassifier
algorithm2 = DecisionTreeClassifier(random_state=random_seed)

# 隨機森林（4.3.7）
from sklearn.ensemble import RandomForestClassifier
algorithm3 = RandomForestClassifier(random_state=random_seed)

# XGBoost（4.3.8）
from xgboost import XGBClassifier
algorithm4 = XGBClassifier(random_state=random_seed)

algorithms = [algorithm1, algorithm2, algorithm3, algorithm4]

# 利用交叉驗證選擇最佳演算法
from sklearn.model_selection import StratifiedKFold
stratifiedkfold = StratifiedKFold(n_splits=3)

from sklearn.model_selection import cross_val_score
for algorithm in algorithms:
    # 進行交叉驗證
    scores = cross_val_score(algorithm , x_train, y_train,
        cv=stratifiedkfold, scoring='accuracy')
    score = scores.mean()
    name = algorithm.__class__.__name__
    print(f'平均分數 :  {score:.4f}  個別分數 : {scores}  {name}')

"""#### 結論
XGBboost　是 4 個候選演算法中 AUC 最高的  
-> 接下來的步驟使用 XGBoost

### 5.1.7 訓練、預測、評估
"""

# 選擇演算法
# 使用 XGBoost
algorithm = XGBClassifier(random_state=random_seed)

# 訓練
algorithm.fit(x_train, y_train)

# 預測
y_pred = algorithm.predict(x_test)

# 評估

# 輸出混淆矩陣
# from sklearn.metrics import confusion_matrix
# df_matrix = make_cm(
#     confusion_matrix(y_test, y_pred), ['0', '1', '2','3','4','5','6'])
# display(df_matrix)

# 計算精準率、召回率及 F 分數
# from sklearn.metrics import precision_recall_fscore_support
# precision, recall, fscore, _ = precision_recall_fscore_support(
#     y_test, y_pred, average='binary')
# print(f'精確性 : {precision:.4f}  召回率 : {recall:.4f}  F 分數 : {fscore:.4f}')

# """### 5.1.8 調整

# #### 率值的次數分佈圖
# """

# # 機率值的次數分佈圖
import seaborn as sns

# # 取得 y=1 的機率值
# y_proba1 = algorithm.predict_proba(x_test)[:,1]

# # 將資料依 y_test=0 與 y_test=1 進行分割
# y0 = y_proba1[y_test==0]
# y1 = y_proba1[y_test==1]

# # 繪製散佈圖
# plt.figure(figsize=(6,6))
# plt.title('機率值的次數分佈')
# sns.distplot(y1, kde=False, norm_hist=True,
#     bins=50, color='b', label='成功')
# sns.distplot(y0, kde=False, norm_hist=True,
#     bins=50, color='k', label='失敗')
# plt.xlabel('機率值')
# plt.legend()
# plt.show()

# """#### 利用 predict_proba 函式預測閾值為 0.5 以外時的情形
# （參考 4.4 節）
# """

# # 定義可改變閾值的預測函式
# def pred(algorithm, x, thres):
#     # 取得機率值（矩陣）
#     y_proba = algorithm.predict_proba(x)
    
#     # 預測結果為 1 的機率值
#     y_proba1 =  y_proba[:,1]
    
#     # 預測結果為 1 的機率值 > 閾值
#     y_pred = (y_proba1 > thres).astype(int)
#     return y_pred

# # 以 0.05 為間距逐次改變閾值，並計算精確性、召回率及 F 分數
# thres_list = np.arange(0.5, 0, -0.05)

# for thres in thres_list:
#     y_pred = pred(algorithm, x_test, thres)
#     pred_sum =  y_pred.sum()
#     precision, recall, fscore, _ = precision_recall_fscore_support(
#         y_test, y_pred, average='binary')
#     print(f'閾值 : {thres:.2f} 陽性預測數 : {pred_sum}\
#  精確性 : {precision:.4f} 召回率 : {recall:.4f}  F 分數 : {fscore:.4f})')

# # 最大化 F 分數的閾值為 0.30
# y_final = pred(algorithm, x_test, 0.30)

# # 輸出混淆矩陣
# df_matrix2 = make_cm(
#     confusion_matrix(y_test, y_final), ['失敗', '成功'])
# display(df_matrix2)

# # 計算精確性、召回率與 f1 值
# precision, recall, fscore, _ = precision_recall_fscore_support(
#     y_test, y_final, average='binary')
# print(f'精確性 : {precision:.4f}  召回率 : {recall:.4f}\
#   F 分數: {fscore:.4f}')

# """### 5.1.9 重要性分析"""

# 重要性分析

# 取得重要性向量
importances = algorithm.feature_importances_

# 以項目名稱為鍵，生成 Series
w = pd.Series(importances, index=x.columns)

# 按值的大小排序
u = w.sort_values(ascending=False)

# 只提取前 10 個
v = u[:10]

# 繪製重要性的直方圖
plt.title('輸入項目的重要性')
plt.bar(range(len(v)), v, color='b', align='center')
plt.xticks(range(len(v)), v.index, rotation=90)
plt.show()

column = 'ab_OpenPriecRate'

sns.distplot(x_test[y_test==1][column], kde=False, norm_hist=True,
             bins=5, color='b', label='成功')
sns.distplot(x_test[y_test==0][column], kde=False, norm_hist=True,
             bins=5, color='k', label='失敗')

plt.legend()
plt.show()

column = 'ac_OpenPriecRate'

sns.distplot(x_test[y_test==1][column], kde=False, norm_hist=True,
             bins=50, color='b', label='成功')
sns.distplot(x_test[y_test==0][column], kde=False, norm_hist=True,
             bins=50, color='k', label='失敗')

plt.legend()
plt.show()

column = 'kShadow'

sns.distplot(x_test[y_test==1][column], kde=False, norm_hist=True,
            bins=5,color='b', label='成功')
sns.distplot(x_test[y_test==0][column], kde=False, norm_hist=True,
             bins=5,color='k', label='失敗')

plt.legend()
plt.show()

column = 'lastVolRate'

sns.distplot(x_test[y_test==1][column], kde=False, norm_hist=True,
            bins=5,color='b', label='成功')
sns.distplot(x_test[y_test==0][column], kde=False, norm_hist=True,
             bins=5,color='k', label='失敗')

plt.legend()
plt.show()

column = 'avg5VolRate'

sns.distplot(x_test[y_test==1][column], kde=False, norm_hist=True,
            bins=5,color='b', label='成功')
sns.distplot(x_test[y_test==0][column], kde=False, norm_hist=True,
             bins=5,color='k', label='失敗')

plt.legend()
plt.show()

