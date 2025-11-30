import twstock
stock = twstock.Stock('2317')  # 以鴻海的股票代號建立 Stock 物件

stock.fetch(2020,1) # 取得 2020 年 1 月的資料
stock.fetch_31()    # 取得最近 31 日的資料
# stock.fetch_from(2020,1) # 取得 2020 年 1 月至今的資料