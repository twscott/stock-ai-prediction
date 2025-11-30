# 選取最佳 Algorithm
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from IPython.display import display
from matplotlib import font_manager as fm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pymysql
import warnings
random_seed = 123
# 將字型新增到 matplotlib
# fm.fontManager.addfont('./TaipeiSansTCBeta-Regular.ttf')

# 用來顯示資料框的函式

warnings.filterwarnings('ignore')
plt.rcParams["font.sans-serif"] = "mingliu"  # 繪圖中文字型
plt.rcParams["axes.unicode_minus"] = False
columns = [
    'instCnt', 'c_instCnt', 'StockDiffRate', 'c_StockDiffRate',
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
    command = "SELECT `TransDate`,`StockID`,`StockName`,`grade`,`instCnt`, c_instCnt,`ab_OpenPriecRate`,`ac_OpenPriecRate`, `bc_OpenPriecRate`, `StockDiffRate`,`c_StockDiffRate`,`kShadow`,`c_kShadow`,`lastVolRate`,c_lastVolRate, `avg5VolRate`,c_avg5VolRate , `boolUpDeviation`, c_boolUpDeviation,`boolDownDeviation`, c_boolDownDeviation, `boolKaikouCnt`, c_boolKaikouCnt, `quanziRate`, c_quanziRate, turnoverRate, `c_turnoverRate` FROM `ai_data_1` where `TransDate` >= '{0}' and `TransDate` <= '{1}' and a_StockPrice > 0 and b_StockPrice > 0 and c_StockPrice > 0 "
    df = pd.read_sql(command.format(startDate, endDate), conn)
    return df


# 主程式
# pd.options.mode.chained_assignment = None  # 取消顯示pandas資料重設警告
# filename = 'twstockyear2019.csv'
# df = pd.read_csv(filename, encoding='big5')  # 以pandas讀取檔案
srcData = get_from_db('2022-11-1', '2022-11-23')
# 將載入的資料匯入資料框

df = srcData[['instCnt', 'c_instCnt', 'StockDiffRate', 'c_StockDiffRate',
              'ab_OpenPriecRate', 'ac_OpenPriecRate', 'bc_OpenPriecRate', 'kShadow', 'c_kShadow', 'lastVolRate', 'c_lastVolRate', 'avg5VolRate', 'c_avg5VolRate', 'boolUpDeviation', 'c_boolUpDeviation', 'boolDownDeviation', 'c_boolDownDeviation', 'boolKaikouCnt', 'c_boolKaikouCnt', 'quanziRate', 'c_quanziRate', 'turnoverRate', 'c_turnoverRate']]
print(df[20:25])

# 取得標準答案
y = srcData[['grade']]
# 顯示標準答案的第 20 到 24 列
print(y[20:25])


# 確認資料的統計資訊
# 確認輸入資料的列數與行數
print(df.shape)
print()

# 確認標準答案中各級別的的個數
print(y.value_counts())

# 提取標準答案= 7（最好）之資料
df0 = df[y == 7]

# 提取標準答案= 1（最差）之資料
df1 = df[y == 1]

display(df0.head())
display(df1.head())

# 設定圖形大小
plt.figure(figsize=(6, 6))
# 將目標變數為 0 的資料繪製於散佈圖
plt.scatter(df0['ab_OpenPriecRate'], df0['bc_OpenPriecRate'], marker='x',
            c='b', label='最好')

# 將目標變數為 1 的資料繪製於散佈圖
plt.scatter(df1['ab_OpenPriecRate'], df1['bc_OpenPriecRate'], marker='s',
            c='k', label='最差')

# 顯示網格
plt.grid()

# 顯示標籤
plt.xlabel('ab_OpenPriecRate')
plt.ylabel('bc_OpenPriecRate')

# 顯示圖例
plt.legend()

# 繪製圖形
plt.show()

# 將輸入資料縮減至 2 個項目
input_columns = ['ab_OpenPriecRate', 'bc_OpenPriecRate']
x = df[input_columns]
display(x.head())

# 訓練資料與驗證資料的分割
x_train, x_test, y_train, y_test = train_test_split(
    x, y, train_size=0.7, test_size=0.3, random_state=random_seed)

# 確認分割結果（元素數）

print(x_train.shape)
print(x_test.shape)
print(y_train.shape)
print(y_test.shape)

# 確認分割結果（資料內容）

display(x_train.head())
display(x_test.head())
display(y_train.head())
display(y_test.head())

"""### 3.3.5 (5) 選擇演算法"""

# 選擇演算法
algorithm = LogisticRegression(random_state=random_seed)

"""### 3.3.6 (6) 訓練"""

# 訓練

algorithm.fit(x_train, y_train)
print(algorithm)
# algorithm.get_params()

"""### 3.3.7 (7) 預測"""

# 預測

# 呼叫 predict 函式
y_pred = algorithm.predict(x_test)

# 確認結果
print(y_pred)

"""### 3.3.8 (8) 評估"""

# 比較標準答案與預測結果

# 標準答案 前 10 筆
# 由於 y_test 為 Series，因此利用 values 將其轉換成 NumPy
y_test10 = y_test[:10].values
print(y_test10)

# 預測結果　前 10 筆
y_pred10 = y_pred[:10]
print(y_pred10)

# 計算正確答案的數量

# 標準答案 = 預測結果
w1 = (y_test10 == y_pred10)
print(w1)

# 標準答案的數量
w2 = w1.sum()
print(w2)
