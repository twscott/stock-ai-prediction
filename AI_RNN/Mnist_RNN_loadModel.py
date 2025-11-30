import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.preprocessing import MinMaxScaler
from keras.models import load_model
plt.rcParams["font.sans-serif"] = "mingliu"  #繪圖中文字型
plt.rcParams["axes.unicode_minus"] = False 

filename = '2020-0901_1010.csv' #2020/09/01~2020/10/10
df = pd.read_csv(filename, encoding='big5') #以pandas讀取檔案
USD=pd.DataFrame(df['美元／新台幣'])
data_all = np.array(USD).astype(float)    # 轉為浮點型別矩陣

scaler = MinMaxScaler() # 建立 MinMaxScaler 物件  
data_all = scaler.fit_transform(data_all)  # 將數據縮放為 0~1之間

TIME_STEPS=7 #讀取後面7天的資料
data = []
for i in range(len(data_all) - TIME_STEPS):
    # 每筆 data 資料有 8 欄
    data.append(data_all[i: i + TIME_STEPS + 1]) 
    
reshaped_data = np.array(data).astype('float64')
test_x = reshaped_data[:, :-1] # 第 1至第7個欄位為 特徵
test_y = reshaped_data[:, -1]  # 第 8個欄位為 標籤

#從 HDF5 檔案中載入模型
print("載入模型 Mnist_Rnn_model.h5")
model = load_model('Mnist_Rnn_model.h5')
    
# 以 predict方法預測，返回值是數值
predict = model.predict(test_x)
predict = np.reshape(predict, (predict.size, )) #轉換為1維矩陣
predict_y = scaler.inverse_transform([[i] for i in predict]) # 數據還原
test_y = scaler.inverse_transform(test_y)  # 數據還原

# 以 matplotlib 繪圖
plt.plot(predict_y, 'b:') #預測
plt.plot(test_y, 'r-')    #美金匯率
plt.legend(['預測', '美金匯率'])
plt.show()