import pymysql
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.preprocessing import MinMaxScaler
from keras.models import Sequential
from keras.layers import SimpleRNN, Dropout, Dense
import pymysql


def load_from_db(stockID):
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
    command = "SELECT a.`StockDate`,a.`StockID`, a.`EndPrice`, a.`OpenPriec`, b.`OpenPriec` y_OpenPriec, b.`EndPrice` y_EndPrice,b.`HPrice` y_HPrice, b.`LPrice` y_LPrice, b.`MA5` y_MA5, b.`MA20` y_MA20, b.`Vol` y_Vol,b.`MV5` y_MV5, b.`MV14` y_MV14, b.`MV35` y_MV35 FROM `stock60days` a inner join stock60days b on a.`StockID`=b.`StockID` and b.`StockDate` = a.`lastDate` where b.`MV35` > 0 and a.stockid='1727' "
    df = pd.read_sql(command, conn)
    return df


plt.rcParams["font.sans-serif"] = "mingliu"  # 繪圖中文字型
plt.rcParams["axes.unicode_minus"] = False
pd.options.mode.chained_assignment = None  # 取消顯示pandas資料重設警告

data_all = load_from_db('1123')
scaler = MinMaxScaler()  # 建立 MinMaxScaler 物件
df = scaler.fit_transform(data_all)  # 將數據縮放為 0~1之間

TIME_STEPS = 7  # 讀取後面7天的資料
data = []
# data 資料共有 (2650-7)=2643筆
for i in range(len(data_all) - TIME_STEPS):
    # 每筆 data 資料有 8 欄
    data.append(data_all[i: i + TIME_STEPS + 1])

reshaped_data = np.array(data).astype('float64')
x = reshaped_data[:, :-1]  # 第 1至第7個欄位為 特徵
y = reshaped_data[:, -1]  # 第 8個欄位為 標籤
# print(x.shape,y.shape) # (2643, 7, 1) (2643, 1)

split = 0.8
split_boundary = int(reshaped_data.shape[0] * split)
train_x = x[: split_boundary]  # 前 80% 為 train 的特徵
test_x = x[split_boundary:]   # 最後 20% 為 test 的特徵

train_y = y[: split_boundary]  # 前 80% 為 train 的 label
test_y = y[split_boundary:]   # 最後 20% 為 test 的 label

# train_x 共 2643*0.8=2114 筆, test_x 共 2643*0.2=529 筆
# print(train_x.shape,train_y.shape) # (2114, 7, 1) (2114, 1)
# print(test_x.shape,test_y.shape)   # (529, 7, 1) (529, 1)

# 建立 SimpleRNN 模型
model = Sequential()
# 隱藏層：256 個神經元，input_shape：(7,1)
INPUT_SIZE = 1
model.add(SimpleRNN(input_shape=(TIME_STEPS, INPUT_SIZE), units=256, unroll=False))
model.add(Dropout(0.2))  # 建立拋棄層，拋棄比例為20%
model.add(Dense(units=1))  # 輸出層：1 個神經元
# model.summary() #顯示模型

# 定義訓練方式
model.compile(loss="mse", optimizer="adam", metrics=['accuracy'])

# 訓練資料保留 10%作驗證,訓練100次、每批次讀取200筆資料，顯示簡易訓練過程
model.fit(train_x, train_y, batch_size=200,
          epochs=100, validation_split=0.1, verbose=2)

# 以 predict方法預測，返回值是數值
predict = model.predict(test_x)
# print(predict[0:10])
predict = np.reshape(predict, (predict.size, ))  # 轉換為1維矩陣
predict_y = scaler.inverse_transform([[i] for i in predict])  # 數據還原
test_y = scaler.inverse_transform(test_y)  # 數據還原
# print(predict_y[0:10])
# print(test_y[0:10])

# 以 matplotlib 繪圖
plt.plot(predict_y, 'b:')  # 預測
plt.plot(test_y, 'r-')  # 美金匯率
plt.legend(['預測', '美金匯率'])
plt.show()
