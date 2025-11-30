import pymysql
import csv
import pandas as pd
#import twstock
import os
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = "mingliu"  # 繪圖中文字型
plt.rcParams["axes.unicode_minus"] = False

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
command = "SELECT a.`StockDiffRate`, b.`kShadow` y_kShadow, b.`upShadow` y_upShadow, b.`downShadow` y_upShadow , (a.`OpenPriec`-a.lastPrice)/a.lastPrice openRate, (b.`OpenPriec`-b.lastPrice)/b.lastPrice y_openRate , (b.`HPrice` - b.lastPrice)/b.lastPrice y_hRate , (b.`LPrice`- b.lastPrice)/b.lastPrice y_lRate , b.`lastVolRate` y_lastVolRate , b.`avg5VolRate` y_avg5VolRate from `tradedata` `a` join `tradedata` `b` on `a`.`StockID` = `b`.`StockID` and `a`.`lastDate` = `b`.`TransDate` where a.`StockDiffRate` is not null having y_openRate is not null order by a.`TransDate` "
df = pd.read_sql("select * from tab_name", conn)

if not os.path.isfile(filepath):  # 如果檔案不存在就建立檔案
    stock = twstock.Stock('2317')  # 以鴻海的股票代號建立 Stock 物件
    stocklist = stock.fetch(2019, 1)  # 2019 年 1 月

    title = ["日期", "成交股數", "成交金額", "開盤價", "最高價", "最低價", "收盤價", "漲跌價差", "成交筆數"]
    data = []
    for stock in stocklist:
        strdate = stock.date.strftime("%Y-%m-%d")  # 將datetime物件轉換為字串
        # 讀取 日期,成交股數,成交金額,開盤價,最高價,最低價,收盤價,漲跌價差,成交筆數
        li = [strdate, stock.capacity, stock.turnover, stock.open, stock.high,
              stock.low, stock.close, stock.change, stock.transaction]
        data.append(li)

    outputfile = open(filepath, 'w', newline='', encoding='big5')  # 開啟檔案
    outputwriter = csv.writer(outputfile)  # 以csv格式寫入檔案
    outputwriter.writerow(title)  # 寫入標題
    for dataline in data:  # 寫入資料
        outputwriter.writerow(dataline)
    outputfile.close()  # 關閉檔案

pdstock = pd.read_csv(filepath, encoding='big5')  # 以pandas讀取檔案
pdstock['日期'] = pd.to_datetime(pdstock['日期'])  # 轉換日期欄位為日期格式
pdstock.plot(kind='line', figsize=(12, 6), x='日期',
             y=['收盤價', '最低價', '最高價'])  # 繪製統計圖
