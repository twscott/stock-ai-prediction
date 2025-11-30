import pandas as pd
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = "mingliu"  #繪圖中文字型
plt.rcParams["axes.unicode_minus"] = False 

filename = '8514FC84-4B9F-4D68-9429-AD7BA297AFF8.csv' #2010/01/01~2020/10/07
df = pd.read_csv(filename, encoding='big5') #以pandas讀取檔案
df.plot(kind='line',figsize=(12,6),x='日期',y=['美元／新台幣'])