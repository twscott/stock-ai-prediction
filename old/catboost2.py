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
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, roc_curve
from catboost import CatBoostClassifier

# Assuming x_train, y_train, x_test, y_test are already defined

# Apply SMOTE to the training data
smote = SMOTE(random_state=42)
x_train_resampled, y_train_resampled = smote.fit_resample(x_train, y_train)

# Calculate scale_pos_weight
scale_pos_weight = len(y_train_resampled[y_train_resampled == 0]) / len(y_train_resampled[y_train_resampled == 1])

# Define the parameter grid for CatBoost
param_grid = {
    'depth': [3, 6, 9],
    'learning_rate': [0.01, 0.1, 0.2],
    'iterations': [100, 200, 300],
    'scale_pos_weight': [scale_pos_weight]
}

# Initialize the CatBoost model without auto_class_weights
model = CatBoostClassifier(loss_function='Logloss', eval_metric='F1', verbose=0)

# Initialize GridSearchCV with n_jobs=1 to use a single thread
grid_search = GridSearchCV(estimator=model, param_grid=param_grid, scoring='f1', cv=5, verbose=1, n_jobs=1)

# Fit GridSearchCV
grid_search.fit(x_train_resampled, y_train_resampled)

# Get the best parameters
best_params = grid_search.best_params_
print(f"Best parameters found: {best_params}")

# Train the model with the best parameters
best_model = CatBoostClassifier(**best_params, verbose=0)
best_model.fit(x_train_resampled, y_train_resampled)

# Predict probabilities
y_prob_test = best_model.predict_proba(x_test)[:, 1]

# Calculate ROC AUC
roc_auc = roc_auc_score(y_test, y_prob_test)
print(f"ROC AUC: {roc_auc}")

# Plot ROC curve
fpr, tpr, thresholds = roc_curve(y_test, y_prob_test)
plt.figure()
plt.plot(fpr, tpr, color='darkorange', lw=2, label='ROC curve (area = %0.2f)' % roc_auc)
plt.plot([0, 1], [0, 1], color='navy', lw=2, linestyle='--')
plt.xlim([0.0, 1.0])
plt.ylim([0.0, 1.05])
plt.xlabel('False Positive Rate')
plt.ylabel('True Positive Rate')
plt.title('Receiver Operating Characteristic')
plt.legend(loc="lower right")
plt.show()

# Further adjust the decision threshold
thresholds = np.arange(0.75, 0.95, 0.01)
best_threshold = 0.8
best_f1 = 0
for threshold in thresholds:
    y_pred_test = (y_prob_test >= threshold).astype(int)
    report = classification_report(y_test, y_pred_test, zero_division=0, output_dict=True)
    f1 = report['1']['f1-score']
    if f1 > best_f1:
        best_f1 = f1
        best_threshold = threshold
    print(f"Threshold: {threshold}")
    print("Classification Report:")
    print(classification_report(y_test, y_pred_test, zero_division=0))
    print("Confusion Matrix:")
    print(confusion_matrix(y_test, y_pred_test))

print(f"Best Threshold: {best_threshold} with F1-Score: {best_f1}")

# Plot feature importance
importance_df = pd.DataFrame({
    'feature': ['s0maxPAR', 's0maxAmt', 's0pAmt', 's0nAmt', 's0pAmt2', 's0nAmt2', 's1maxPAR', 's1maxAmt', 's1pAmt', 's1nAmt', 's1pAmt2', 's1nAmt2', 'S0zhujin', 'S1zhujin'],
    'weight': best_model.get_feature_importance()
})

importance_df = importance_df.sort_values(by='weight', ascending=False)
print(importance_df)

plt.figure(figsize=(10, 6))
plt.barh(importance_df['feature'], importance_df['weight'])
plt.xlabel('Feature Importance')
plt.ylabel('Feature')
plt.title('Feature Importance in CatBoostClassifier')
plt.gca().invert_yaxis()
plt.show()