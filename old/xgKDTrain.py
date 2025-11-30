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
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GridSearchCV
from sklearn.metrics import classification_report


import pickle
import sqlalchemy
from sqlalchemy import create_engine
# 用來顯示資料框的函式
from IPython.display import display
import sys

dataSrc = 's60'  #trade or s60
period = '2d'  #2d or ontime
savPath = 'D:\\mywork\\'

ai_sav='frst'
filename = savPath + 'forest_trade_ontime.sav'

print('\n\n*****  processing train/ ' + ai_sav + '/ ' +  dataSrc +  '/ ' + period + '\n\n')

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
    dataSrc='trade'
    period=='ontime'
    command = "SELECT b.transDate PredictDate , d.transDate futureDate, b.stockid, ai_grade3(d.StockPrice, b.stockPrice) grade , a.`maxPAR` s0maxPAR, a.`maxAmt` s0maxAmt, a.posAmtCnt s0pAmt, a.negAmtCnt s0nAmt, a.paRatePosCnt s0pAmt2, a.paRateNegCnt s0nAmt2, f.`maxPAR` s1maxPAR , f.`maxAmt` s1maxAmt, f.posAmtCnt s1pAmt, f.negAmtCnt s1nAmt, f.paRatePosCnt s1pAmt2, f.paRateNegCnt s1nAmt2, (a.`panVol50CntPos` * 3 + a.`panVol50CntNeg` - a.`panVol5CntPos` * 3 - a.`panVol5CntNeg`) S0zhujin, (f.`panVol50CntPos` * 3 + f.`panVol50CntNeg` - f.`panVol5CntPos` * 3 - f.`panVol5CntNeg`) S1zhujin FROM `alertlist` a inner join tradeData b on a.stockid = b.stockid and a.alertDate = b.TransDate inner join tradeData c on a.stockid = c.stockid and a.alertDate = c.lastDate left join tradeData d on a.stockid = d.stockid and c.TransDate = d.lastDate inner join alertList f on f.stockid = a.stockid and f.alertDate = b.lastDate inner join tradeData g on g.stockid = a.stockid and g.TransDate = b.lastDate where priceRate(g.StockPrice, g.MA5) <=1 and priceRate(g.StockPrice, g.MA10) <= 1 and g.StockDiffRate < 1 and PriceRate(b.OpenPriec, b.lastPrice) >= 2 order by PredictDate"
      
    df = pd.read_sql(command.format(startDate, endDate), conn)
    filename = savPath + ai_sav + '_' + dataSrc + '_' + period + '.sav'
    return df, filename


# 將 bank-full.csv 載入資料框中
#df_all = pd.read_csv('bank-full.csv', sep=';')
df_all,filename = get_from_db('2022-7-1', '2022-12-6')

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
rate = df_all['grade'].value_counts()[1]/len(df_all)
# rate=0.5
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

def process_prd_result(score, df_all, y_test, y_pred, prd_param=0):
    # Print the predicted values and the actual values for comparison
    print("3.Predicted values:", y_pred_test)
    print("3.Actual values:", y_test)
    
    df_all['preds'] = np.hstack([y_test, y_pred])
    pymysql.install_as_MySQLdb()
    fieldPrd = ai_sav + dataSrc + 'Train' + period   #frstS60Prd2d
    fieldScore = ai_sav + '_Score_' + dataSrc + "_" + period
    command="insert into ai_predict (stockDate, StockID, " + fieldPrd + ", " + fieldScore + ") values('{1}', '{2}' , {0}, {4}) ON DUPLICATE KEY update " + fieldPrd + "={0}, " +  fieldScore + " = {4}"
    
    engine =create_engine('mysql://root:@127.0.0.1:3306/sst?charset=utf8')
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
#x = df_all2[['PredictDate','futureDate','stockid','grade','s0maxPAR','s0maxAmt','s0pAmt','s0nAmt','s0pAmt2','s0nAmt2', 's1maxPAR','s1maxAmt','s1pAmt','s1nAmt','s1pAmt2','s1nAmt2']]
x = df_all2[['s0maxPAR','s0maxAmt','s0pAmt','s0nAmt','s0pAmt2','s0nAmt2', 's1maxPAR','s1maxAmt','s1pAmt','s1nAmt','s1pAmt2','s1nAmt2', 'S0zhujin', 'S1zhujin']]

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
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from imblearn.over_sampling import SMOTE
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.inspection import permutation_importance
import xgboost as xgb

# Assuming x_train, y_train, x_test, y_test are already defined

# Apply SMOTE to the training data
smote = SMOTE(random_state=42)
x_train_resampled, y_train_resampled = smote.fit_resample(x_train, y_train)

# Determine the number of classes
num_classes = len(np.unique(y_train_resampled))

# Define the XGBoost model
model = xgb.XGBClassifier(max_depth=6, learning_rate=0.1, n_estimators=100, silent=True, objective='multi:softmax', num_class=num_classes)

# Train the model
model.fit(x_train_resampled, y_train_resampled)

# Predict probabilities
y_prob_test = model.predict_proba(x_test)[:, 1]

# Set a higher threshold to avoid false positives
threshold = 0.7
y_pred_test = (y_prob_test >= threshold).astype(int)

# Evaluate the model
score = model.score(x_test, y_test)
print("Score:", score)
print("Classification Report:")
print(classification_report(y_test, y_pred_test, zero_division=0))
print("Confusion Matrix:")
print(confusion_matrix(y_test, y_pred_test))

# Calculate permutation importance
perm_importance = permutation_importance(model, x_test, y_test, n_repeats=30, random_state=42)

# Create a DataFrame for feature importances
importance_df = pd.DataFrame({
    'feature': ['s0maxPAR', 's0maxAmt', 's0pAmt', 's0nAmt', 's0pAmt2', 's0nAmt2', 's1maxPAR', 's1maxAmt', 's1pAmt', 's1nAmt', 's1pAmt2', 's1nAmt2', 'S0zhujin', 'S1zhujin'],
    'weight': perm_importance.importances_mean
})

# Sort and print feature importances
importance_df = importance_df.sort_values(by='weight', ascending=False)
print(importance_df)

# Plot feature importance
plt.figure(figsize=(10, 6))
plt.barh(importance_df['feature'], importance_df['weight'])
plt.xlabel('Feature Importance')
plt.ylabel('Feature')
plt.title('Feature Importance in XGBClassifier')
plt.gca().invert_yaxis()
plt.show()