import pymysql
# import charts
# 資料庫設定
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

# 執行指令
command = "SELECT a.`StockDiffRate`, b.`kShadow` y_kShadow, b.`upShadow` y_upShadow, b.`downShadow` y_upShadow , (a.`OpenPriec`-a.lastPrice)/a.lastPrice openRate, (b.`OpenPriec`-b.lastPrice)/b.lastPrice y_openRate , (b.`HPrice` - b.lastPrice)/b.lastPrice y_hRate , (b.`LPrice`- b.lastPrice)/b.lastPrice y_lRate , b.`lastVolRate` y_lastVolRate , b.`avg5VolRate` y_avg5VolRate from `tradedata` `a` join `tradedata` `b` on `a`.`StockID` = `b`.`StockID` and `a`.`lastDate` = `b`.`TransDate` where a.`StockDiffRate` is not null having y_openRate is not null order by a.`TransDate` "
with conn.cursor() as cursor:
    # 新增資料指令
    cursor.execute(command)
    # 取得所有資料
    result = cursor.fetchall()
    print(result)
#df = pd.read_sql("select * from tab_name", conn)
