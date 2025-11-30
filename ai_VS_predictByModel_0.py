from sqlalchemy import create_engine, text
import pandas as pd
import pickle
import sys
import os
from datetime import datetime
import pymysql


# MySQL 連接設定
db_settings = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "db": "sst",
    "charset": "utf8"
}

# 建立與 MySQL 的連接
def get_sql_connection():
    try:
        conn = pymysql.connect(**db_settings)
        return conn
    except Exception as ex:
        print(f"Error connecting to the database: {ex}")
        return None

# 建立 SQLAlchemy 引擎
engine = create_engine(f"mysql+pymysql://{db_settings['user']}:{db_settings['password']}@{db_settings['host']}/{db_settings['db']}")

# Function to load model from file
def load_model(model_file, loading_path):
    model_path = os.path.join(loading_path, model_file)
    try:
        with open(model_path, 'rb') as file:
            model = pickle.load(file)
        return model
    except FileNotFoundError:
        print(f"Error loading {model_file}: Model file '{model_path}' not found.")
        return None
    except Exception as e:
        print(f"Error loading {model_file}: {e}")
        return None

# Function to fetch thresholds from the database
def fetch_thresholds(engine, dataType):
    threshold_query = f"SELECT `forestthreshold`, `xgthreshold`, dlthreshold, `lastupdate` FROM `ai_params` WHERE `DataType`='{dataType}' ORDER BY `AI_ID` desc LIMIT 1;"
    thresholds = pd.read_sql(threshold_query, engine).iloc[0]
    return thresholds['forestthreshold'], thresholds['xgthreshold'], thresholds['dlthreshold']

def execute_sql_command(sqlStr):
    # Execute the SQL command
    with engine.connect() as connection:
        connection.execute(text(sqlStr))
        # print(f"Executed SQL command: {sqlStr}")

# a,b 今天 g 昨天 h 前天
def fetch_sql(online=0, datatype='amt', trainType='a'):
    command = """
    SELECT b.stockid, a.alertDate AS stockDate, 

        a.`maxPAR` maxPAR, a.`maxAmt` maxAmt, a.posAmtCnt - a.negAmtCnt amtDiff, 		
        a.paRatePosCnt - a.paRateNegCnt zhuDiff,
        (a.`panVol50CntPos` * 3 + a.`panVol5CntPos` - a.`panVol50CntNeg` * 3 - a.`panVol5CntNeg`) S0zhujin,
		
        # b.stockDiffRate as StockDiffRate,  
        a.maxP5VR,           
        priceRate(g.StockPrice, g.MA5) guai5 , priceRate(g.StockPrice, g.MA10) guai10,
        priceRate(g.StockPrice, g.MA20) guai20 , priceRate(g.StockPrice, g.MASeason) guai60,
		
        if(g.kShadow < -99, 0,g.kShadow) gkShadow, g.lastVolRate glastVolRate, g.avg5VolRate gavg5VolRate,  
		if(h.kShadow < -99, 0,h.kShadow) hkShadow, h.lastVolRate hlastVolRate, h.avg5VolRate havg5VolRate,
		
		#PriceRate(b.HPrice , g.StockPrice) bHRate, PriceRate(b.LPrice, g.StockPrice) bLRate,
		PriceRate(g.HPrice , g.StockPrice) gHRate, PriceRate(g.LPrice, g.StockPrice) gLRate,
        PriceRate(h.HPrice , h.StockPrice) hHRate, PriceRate( h.LPrice, h.StockPrice) hLRate,
		
        g.instantMass ginstantMass, h.instantMass hinstantMass,
        g.StockDiffRate gStockDiffRate, h.StockDiffRate hStockDiffRate,
        
        RFR(b.instantRise,b.messRise,b.instantFall,b.messFall) bRFR,
        RFR(g.instantRise,g.messRise,g.instantFall,g.messFall) gRFR,
		RFR(h.instantRise,h.messRise,h.instantFall,h.messFall) hRFR, 
		
        PriceRate(b.OpenPriec, b.lastPrice) bOenpRrice,
        PriceRate(g.OpenPriec, g.lastPrice) gPriceRate,
		PriceRate(h.OpenPriec, h.lastPrice) hOenpRrice,
       
        g.LowHigh5 gMA,
		
        #`crossedLines`(`b`.`StockPrice`,`b`.`lastPrice`,`b`.`MA5`,`b`.`MA10`,`b`.`MA20`) bCrossedLines,
        `crossedLines`(`g`.`StockPrice`,`g`.`lastPrice`,`g`.`MA5`,`g`.`MA10`,`g`.`MA20`) gCrossedLines,
        `crossedLines`(`h`.`StockPrice`,`h`.`lastPrice`,`h`.`MA5`,`h`.`MA10`,`h`.`MA20`) hCrossedLines,
		
        g.`EndShadow5` gEndShadow5 , h.`EndShadow5` hEndShadow5,
        
        IF(g.MACDNote > '' OR h.MACDNote > '', 1, 0) AS MACDNote , 
        b.jumpKong AS bjumpKong , g.jumpKong AS gjumpKong, h.jumpKong AS hjumpKong, 
       COALESCE(
        CASE 
            WHEN b.StockType = '上市' THEN (TSEUP / (TSEUP + TSEDN))
            WHEN b.StockType = '上櫃' THEN (OTCUP / (OTCUP + OTCDN))
            WHEN b.StockType = '興櫃' THEN (XINUP / (XINUP + XINDN))
            ELSE 0.5
        END,
        0.5
        ) AS dapanrate
    
        FROM alertlist a 
        INNER JOIN tradeData b ON a.stockid = b.stockid AND a.alertDate = b.TransDate  
        INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate 
        INNER JOIN tradeData h ON h.stockid = a.stockid AND h.TransDate = g.lastDate
        INNER JOIN dapan x ON x.dapanDate = b.transDate 
        """
    # Add conditions for 'trainType'
    if trainType == 'a': 
        command += """ AND (TSEUP + OTCUP) / (TSEDN + OTCDN) >= 1.2 """
    elif trainType == 'b':
        command += """ AND (TSEUP + OTCUP) / (TSEDN + OTCDN) >= 0.8 AND (TSEUP + OTCUP) / (TSEDN + OTCDN) < 1.2 """
    elif trainType == 'c':
        command += """ AND (TSEUP + OTCUP) / (TSEDN + OTCDN) < 0.8 """

    # Add conditions based on 'datatype'
    if datatype == 'ych': #昨天被選中
         command += f"""  INNER JOIN 
         (SELECT distinct a.stockid, a.stockDate FROM `ai_predict` a 
          where a.`dataType` in ('aiL5', 'ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'ai5d', 'ai6d', 'aiontime', 'aiontime2', 'aiontimeYch')  
          and (xgboostPredict >= 0.9 or forestPredict >= 0.9 or (xgboostPredict+forestPredict) > 1.7 )) q 
          on q.stockid = a.stockid and q.stockDate = b.lastDate"""

    elif (datatype == 'RFR'):
        command = command + """  where 
            (b.messRise + b.instantMass + b.instantRise + 1)/(b.messFall + b.instantFall) >= 2  
            and (a.posAmtCnt  - a.negAmtCnt >= 1) 
            and PriceRate(g.StockPrice, g.MA5) <= 6 and (a.pApRatePosCnt - pApRateNegCnt) >= 1   
         """    

    elif (datatype == 'apz'):
        command = command + """  where 
            (a.maxAmt >= 3 or maxPAR > 30 or a.`panVol50CntPos` * 3 + a.`panVol5CntPos` >=5 ) 
            and (a.posAmtCnt  - a.negAmtCnt >= 1) 
            and PriceRate(g.StockPrice, g.MA5) <= 6 and (a.pApRatePosCnt - pApRateNegCnt) >= 1   
         """  

    elif(datatype == 'amt'):    
        command = command + """  where 
            (a.maxAmt >= 3.5 ) and ( a.maxPAR >= 8) and (a.posAmtCnt  - a.negAmtCnt >= 1) 
            and PriceRate(g.StockPrice, g.MA5) <= 6 and (a.pApRatePosCnt - pApRateNegCnt) >= 1  
            and (g.stockDiffRate <= 4 )
            and b.stocktype <> '興櫃'   
            having S0zhujin >= 1 
        """    

    elif (datatype == 'bool'):
        command = command + """  where 
        g.stockDiffRate <= 3 
         and a.maxAmt >= 2  and (a.posAmtCnt - a.negAmtCnt) >= 1
         and (g.boolinPosition like '%布林上軌%' or h.boolinPosition like '%布林上軌%') 
         """

    elif (datatype == 'ivst'):
          command = command + """ where 
         g.InvestAmt > h.InvestAmt  and 
         (a.maxamt >= 2 or a.maxPAR >= 5) and g.stockDiffRate <= 3  
    """    
    
    elif (datatype == 'pavr'):
          command = command + """  where  
         a.maxPAR >= 60 and a.maxamt >=2 
         and (g.stockDiffRate <= 2.5 )
         and b.stocktype <> '興櫃'
         """     

    elif (datatype == 'quan'):
          command = command + """ where 
         (g.quanziRate > 12 or h.quanziRate >= 12 )  and (a.maxamt >= 2.5 or a.maxPAR >= 30)
         and (a.posAmtCnt - a.negAmtCnt) >= 1 and g.stockDiffRate <= 2 
         and b.stocktype <> '興櫃' 
         """  

    elif (datatype == 'xin'):
          command = command + """ where 
         (a.maxAmt >= 3  or  a.maxPAR >= 40) and b.stocktype = '興櫃'  
         and a.posAmtCnt - a.negAmtCnt >= 1 
         and g.stockDiffRate <= 2.5  
         """  

    elif (datatype == 'zhu'):
          command = command + """ where 
         PriceRate(g.StockPrice, g.MA5) <= 6  and a.maxAmt >= 3 
         and a.posAmtCnt - a.negAmtCnt >= 2 
         and g.stockDiffRate <= 3 and b.stocktype <> '興櫃'  
         having S0zhujin >= 3  
         """   

    elif(datatype=='gdn'):
        command = command + """
         where 
          (b.stockDiffRate + g.stockDiffRate >= 5  
          or b.stockDiffRate >= 3) 
          and b.panVol5CntNeg >= 1 
          having ( guai5 >= 3 or guai10 >= 3 )    
        """    
    elif(datatype=='gdn2'):
        command = command + """
         where 
          b.panVol5CntNeg >= 1 
          having ( guai5 >= 3 or guai10 >= 3 )    
        """                        
    return command



# ai or ai2d
# a~j  全部今天 g 昨天 h 前天
def fetch_ai_sql(datatype='ai'):
    command = """
        SELECT a.stockid, a.transDate stockDate, 

        IFNULL(b.`forestPredict`, 0) AS amt_forest, IFNULL(b.`xgboostPredict`, 0) AS amt_xg, 
        IFNULL(b.`fscore`, 0) * IFNULL(b.`forestPredict`, 0) + IFNULL(c.`xgscore`, 0) * IFNULL(b.`xgboostPredict`, 0)  AS amt_score, 
        
		IFNULL(c.`forestPredict`, 0) AS pavr_forest, IFNULL(c.`xgboostPredict`, 0) AS pavr_xg, 
        IFNULL(c.`forestPredict`, 0) * IFNULL(c.`fscore`, 0) +  IFNULL(c.`xgboostPredict`, 0) * IFNULL(c.`xgscore`, 0) AS pavr_score, 
		
        IFNULL(d.`forestPredict`, 0) AS zhu_forest, IFNULL(d.`xgboostPredict`, 0) AS zhu_xg, 
        IFNULL(d.`forestPredict`, 0) * IFNULL(d.`fscore`, 0) +  IFNULL(d.`xgboostPredict`, 0) * IFNULL(d.`xgscore`, 0) AS zhu_score, 
		
        IFNULL(e.`forestPredict`, 0) AS bool_forest, IFNULL(e.`xgboostPredict`, 0) AS bool_xg,
        IFNULL(e.`forestPredict`, 0) * IFNULL(e.`fscore`, 0) + IFNULL(e.`xgboostPredict`, 0) *  IFNULL(e.`xgscore`, 0) AS bool_score,
		
        IFNULL(f.`forestPredict`, 0) AS ivst_forest, IFNULL(f.`xgboostPredict`, 0) AS ivst_xg,  
        IFNULL(f.`forestPredict`, 0) * IFNULL(f.`fscore`, 0) + IFNULL(f.`xgboostPredict`, 0) *  IFNULL(f.`xgscore`, 0) AS ivst_score,
		
        IFNULL(i.`forestPredict`, 0) AS quan_forest, IFNULL(i.`xgboostPredict`, 0) AS quan_xg, 
        IFNULL(i.`forestPredict`, 0) * IFNULL(i.`fscore`, 0) + IFNULL(i.`xgboostPredict`, 0) +  IFNULL(i.`xgscore`, 0) AS quan_score  
  
        , g.`maxAmt` maxAmt
        , g.posAmtCnt - g.negAmtCnt amtDiff
        , g.paRatePosCnt - g.paRateNegCnt zhuDiff
        ,(g.`panVol50CntPos` * 3 + g.`panVol5CntPos` - g.`panVol50CntNeg` * 3 - g.`panVol5CntNeg`) S0zhujin, 
        case a.StockType when '上市' then (`TSEUP`/(`TSEUP`+`TSEDN`)) 
        when '上櫃' then (`OTCUP`/(`OTCUP`+`OTCDN`)) 
        when '興櫃' then (`XINUP`/(`XINUP`+`XINDN`)) 
        else 0.5 end dapanrate 

        # a 明天(預測日)， 其他:今天 b:amt, c:pavr, d:zhu, e:bool, f:ivst, i:quan
        FROM tradedata a 
        Inner JOIN `ai_predict` p ON a.transDate = p.stockDate AND p.`StockID` = a.StockID 
        AND p.dataType in('amt', 'pavr', 'zhu', 'bool', 'ivst', 'quan')   
        
        LEFT JOIN `ai_predict` b ON a.transDate = b.stockDate AND b.`StockID` = a.StockID 
        AND b.dataType = 'amt' 
        # and b.xgboostPredict > 2 
        
        LEFT JOIN `ai_predict` c ON a.transDate = c.stockDate AND c.`StockID` = a.StockID 
        AND c.dataType = 'pavr' 
        # and c.xgboostPredict >= 1 and c.forestPredict >=1 

        LEFT JOIN `ai_predict` d ON a.transDate = d.stockDate AND d.`StockID` = a.StockID 
        AND d.dataType = 'zhu' 
        # and d.xgboostPredict + d.forestPredict > 3 

        LEFT JOIN `ai_predict` e ON a.transDate = e.stockDate AND e.`StockID` = a.StockID 
        AND e.dataType = 'bool' 
        # and e.xgboostPredict + e.forestPredict > 2

        LEFT JOIN `ai_predict` f ON a.transDate = f.stockDate AND f.`StockID` = a.StockID 
        AND f.dataType = 'ivst' 
        # and f.xgboostPredict + f.forestPredict > 15 

        LEFT JOIN `ai_predict` i ON a.transDate = i.stockDate AND i.`StockID` = a.StockID 
        AND i.dataType = 'quan' 
        # and i.xgboostPredict > 20 
               
        left join `alertList` g on g.alertDate = a.transDate and g.`StockID` = a.StockID
        inner join dapan x on x.dapanDate = a.transDate"""

    if (datatype == 'ai2d'):
            command += """ Where RFR(a.instantRise,a.messRise,a.instantFall,a.messFall) > 1 """

    command += """ having (amt_forest +amt_xg +  
        + zhu_forest + zhu_xg + bool_forest + bool_xg + ivst_forest + ivst_xg + 
        pavr_forest + pavr_xg + quan_forest + quan_xg) > 0 """
    return command

# ai or ai2d
def fetch_gdnai_sql():   
    command = """
        SELECT a.stockid,  transDate stockDate, 
        
		IFNULL(b.`forestPredict`, 0) AS amt_forest, IFNULL(b.`xgboostPredict`, 0) AS amt_xg, 
        IFNULL(b.`fscore`, 0) * IFNULL(b.`forestPredict`, 0) + IFNULL(c.`xgscore`, 0) * IFNULL(b.`xgboostPredict`, 0)  AS amt_score, 
        
		IFNULL(c.`forestPredict`, 0) AS pavr_forest, IFNULL(c.`xgboostPredict`, 0) AS pavr_xg, 
        IFNULL(c.`forestPredict`, 0) * IFNULL(c.`fscore`, 0) +  IFNULL(c.`xgboostPredict`, 0) * IFNULL(c.`xgscore`, 0) AS pavr_score, 
		
        IFNULL(d.`forestPredict`, 0) AS zhu_forest, IFNULL(d.`xgboostPredict`, 0) AS zhu_xg, 
        IFNULL(d.`forestPredict`, 0) * IFNULL(d.`fscore`, 0) +  IFNULL(d.`xgboostPredict`, 0) * IFNULL(d.`xgscore`, 0) AS zhu_score, 
		
        IFNULL(e.`forestPredict`, 0) AS bool_forest, IFNULL(e.`xgboostPredict`, 0) AS bool_xg,
        IFNULL(e.`forestPredict`, 0) * IFNULL(e.`fscore`, 0) + IFNULL(e.`xgboostPredict`, 0) *  IFNULL(e.`xgscore`, 0) AS bool_score,
		
        IFNULL(f.`forestPredict`, 0) AS ivst_forest, IFNULL(f.`xgboostPredict`, 0) AS ivst_xg,  
        IFNULL(f.`forestPredict`, 0) * IFNULL(f.`fscore`, 0) + IFNULL(f.`xgboostPredict`, 0) *  IFNULL(f.`xgscore`, 0) AS ivst_score,
		
        IFNULL(i.`forestPredict`, 0) AS quan_forest, IFNULL(i.`xgboostPredict`, 0) AS quan_xg, 
        IFNULL(i.`forestPredict`, 0) * IFNULL(i.`fscore`, 0) + IFNULL(i.`xgboostPredict`, 0) +  IFNULL(i.`xgscore`, 0) AS quan_score, 

        IFNULL(j.`forestPredict`, 0) AS gdn_forest, IFNULL(j.`xgboostPredict`, 0) AS gdn_xg, 
        IFNULL(j.`forestPredict`, 0) * IFNULL(j.`fscore`, 0) + IFNULL(j.`xgboostPredict`, 0) +  IFNULL(j.`xgscore`, 0) AS gdn_score  		
  
        , g.`maxAmt` maxAmt
        , g.posAmtCnt - g.negAmtCnt amtDiff
        , g.paRatePosCnt - g.paRateNegCnt zhuDiff
        ,(g.`panVol50CntPos` * 3 + g.`panVol5CntPos` - g.`panVol50CntNeg` * 3 - g.`panVol5CntNeg`) S0zhujin, 
        case a.StockType when '上市' then (`TSEUP`/(`TSEUP`+`TSEDN`)) 
        when '上櫃' then (`OTCUP`/(`OTCUP`+`OTCDN`)) 
        when '興櫃' then (`XINUP`/(`XINUP`+`XINDN`)) 
        else 0.5 end dapanrate 

        
        # a 明天(預測日)， 其他:今天 b:amt, c:pavr, d:zhu, e:bool, f:ivst, i:quan, j:gdn 
        FROM tradedata a 
        Inner JOIN `ai_predict` p ON a.transDate = p.stockDate AND p.`StockID` = a.StockID 
        AND p.dataType in('amt', 'pavr', 'zhu', 'bool', 'ivst', 'quan', 'gdn')   

        LEFT JOIN `ai_predict` b ON a.recDate = b.stockDate AND b.`StockID` = a.StockID 
        AND b.dataType = 'amt' 
        
        LEFT JOIN `ai_predict` c ON a.recDate = c.stockDate AND c.`StockID` = a.StockID 
        AND c.dataType = 'pavr' 

        LEFT JOIN `ai_predict` d ON a.recDate = d.stockDate AND d.`StockID` = a.StockID 
        AND d.dataType = 'zhu' 

        LEFT JOIN `ai_predict` e ON a.recDate = e.stockDate AND e.`StockID` = a.StockID 
        AND e.dataType = 'bool' 

        LEFT JOIN `ai_predict` f ON a.recDate = f.stockDate AND f.`StockID` = a.StockID 
        AND f.dataType = 'ivst' 

        LEFT JOIN `ai_predict` i ON a.recDate = i.stockDate AND i.`StockID` = a.StockID 
        AND i.dataType = 'quan' 
		
		LEFT JOIN `ai_predict` j ON a.recDate = j.stockDate AND j.`StockID` = a.StockID 
        AND j.dataType = 'gdn' 
		# and i.xgboostPredict > 20 
               
        left join `alertList` g on g.alertDate = a.recDate and g.`StockID` = a.StockID
        inner join dapan x on x.dapanDate = a.transDate  
		having gdn_forest >=1 or gdn_xg >= 1 
        """
    return command     

# 從資料庫中讀取資料
def get_from_db_bool(command, start_date, end_date):
    conn = get_sql_connection()
    if conn is None:
        raise ConnectionError("Failed to connect to the database.")
    df = pd.read_sql(command, conn)
    return df

def get_from_db(command, start_date, end_date):
    df = pd.read_sql(command, engine)
    return df


def fetch_data(engine, startdate, enddate, online=0, datatype='amt', trainType='a'):    
    conn = get_sql_connection()
    if conn is None:
        raise ConnectionError("Failed to connect to the database.")
    if(datatype== 'ai' or datatype == 'ai2d' or datatype == 'aiGdn'):
        query = fetch_aisql(online, datatype, trainType)
    else:
        query = fetch_sql(online, datatype, trainType)
    df = pd.read_sql(command, conn)
    return df

# Function to prepare data for model prediction
def prepare_data(df, model):
    # Drop irrelevant columns
    X_test = df.drop(['stockid', 'stockDate'], axis=1)
    
    # Replace empty strings with 0.5 only for the column 'dapanrate'
    if 'dapanrate' in X_test.columns:
        X_test['dapanrate'] = X_test['dapanrate'].replace('', 0.5)
    
    # Convert remaining data to numeric, coercing errors to NaN
    X_test = X_test.apply(pd.to_numeric, errors='coerce')

    if hasattr(model, 'get_booster'):
        missing_features = [feature for feature in model.get_booster().feature_names if feature not in X_test.columns]
        for feature in missing_features:
            X_test[feature] = 0
        X_test = X_test[model.get_booster().feature_names]
    
    return X_test

# Function to make predictions
# def make_predictions(model, X_test, threshold):
#     return (model.predict_proba(X_test)[:, 1] >= float(threshold)).astype(int)
def make_predictions(model, X_test, threshold):
    try:
        # 確保所有的列名都是字串
        X_test.columns = X_test.columns.astype(str)
        column = None

        # 檢查非數值的欄位並打印出具體的值
        for column in X_test.columns:
            if X_test[column].dtype == 'object':  # 找到物件型欄位（非數值型）
                print(f"Non-numeric column found: {column}")
                # 打印出該欄位的前10個值，以檢查具體情況
                print(X_test[column].head(10))
                # 檢查是否存在空字串或其他無法轉換的值
                invalid_values = X_test[column][X_test[column].apply(lambda x: isinstance(x, str) and x.strip() == '')]
                if not invalid_values.empty:
                    print(f"Invalid empty string values in column '{column}':")
                    print(invalid_values)
                raise ValueError(f"Non-numeric or invalid data found in column: {column}")

        # 將空字串替換為 NaN，然後填充為 0.5
        X_test = X_test.replace('', float('nan')).fillna(0.5)

        # 確保所有數據都是數值型
        X_test = X_test.apply(pd.to_numeric, errors='coerce')

        # 預測
        #predictions = model.predict_proba(X_test)[:, 1]
        predictions = model.predict_proba(X_test)[:, 1] / float(threshold)
        return predictions

    except Exception as e:
        print(f"Error making predictions: {e}, column: {column}")
        return None



# Function to insert predictions into the database
# Function to insert predictions into the database
def insert_update_predictions(engine, df, predictions, model_name, dataType, dbDataType=None):
    if dbDataType is None:
        dbDataType = dataType
    record_count = 0
    with engine.connect() as connection:
        for index, row in df.iterrows():
            stock_date = row['stockDate']
            stock_id = row['stockid']
            try:
                predict_value = predictions[index]
            except IndexError:
                print(f"Index {index} out of bounds for predictions array.")
                continue

            if predict_value >= 1:
                sql = f"""
                INSERT INTO `ai_predict` (`stockDate`, `StockID`, `{model_name}Predict`, `dataType`)
                VALUES (:stock_date, :stock_id, :predict_value, :dataType)
                ON DUPLICATE KEY UPDATE `{model_name}Predict` = VALUES(`{model_name}Predict`), `dataType` = VALUES(`dataType`);
                """
                try:
                    connection.execute(text(sql), {
                        'stock_date': stock_date,
                        'stock_id': stock_id,
                        'predict_value': predict_value, 
                        'dataType': dbDataType
                    })
                    record_count += 1  # 增加计数器
                except Exception as e:
                    print(f"Error executing SQL for stock_id {stock_id} on {stock_date}: {e}")
    if record_count > 0:
        print(f"{model_name}/{dataType}  Total records inserted/updated: {record_count}")
    else:
        print(f"No records inserted/updated for {model_name}/{dataType}.")

# Main function to predict once based on parameters
def predict_once(startdate, enddate, model_name, loading_path, datatype, online=0, trainType='a', dbDataType=None):
    #forest_threshold, xg_threshold = fetch_thresholds(engine, datatype)
    srcDataType = datatype

    if(dbDataType=='myGdn'):
        datatype = 'gdn'
    else:
        datatype = datatype

    ex_dataType = datatype + '_' + trainType 

    try:
        forest_threshold, xg_threshold, dl_threshold = fetch_thresholds(engine, ex_dataType)
    except Exception as e:
        print(f"Error fetching thresholds: {e}")
        return
    thresholds = {'deep_learning': dl_threshold, 'forest': forest_threshold, 'xgboost': xg_threshold}

    if model_name not in thresholds or thresholds[model_name] == 0:
        print(f"Model '{model_name}' not found or threshold is zero.")
        return

    if(model_name == 'deep_learning'):
        model_file = f"{ex_dataType}_{model_name}_model.keras"
    else:
        model_file = f"{ex_dataType}_{model_name}_model.pkl"
    model = load_model(model_file, loading_path)

    if model is None:
        print(f"Error loading {model_file}: Model file '{model_file}' not found.")
        return


    # df = fetch_data(engine, startdate, enddate, online, srcDataType)
    if(datatype== 'ai' or datatype == 'ai2d' or datatype == 'aiGdn'):
        query = fetch_aisql(online, datatype, trainType)
    else:
        query = fetch_sql(online, datatype, trainType)

    #中文問題
    if(datatype == 'bool'): 
        df = get_from_db_bool(query, startdate, enddate)
    else:
        df = get_from_db(query, '2022-7-1', '2022-12-6')

    if df.empty:
        print(f"{srcDataType}:No data fetched from the database. ")
        return
    
    # if(datatype == 'ai'):
    #     if(online == 0 and datatype == 'ai'):
    #         sqlStr = f"truncate table `ai_predict` "
    #     elif(online == 1 and datatype == 'ai'):
    #         sqlStr = f"delete from `ai_predict` where `dataType` = '{datatype}' and `stockDate` = CURRENT_DATE "
    #     execute_sql_command(sqlStr)
        
    X_test = prepare_data(df, model)
    if X_test.empty:
        print(f"No valid data for prediction using model '{model_name}'.")
        return

    if thresholds[model_name] == '' :
        print(f"mo threshold value for  '{datatype} {model_name}'.")
        return
    else:
        predictions = make_predictions(model, X_test, thresholds[model_name])
    # 檢查預測結果是否為 None
    if predictions is None:
        print("Predictions could not be made due to an error.")
    else:
        insert_update_predictions(engine, df, predictions, model_name, srcDataType, dbDataType)


def call_adjust_tables():
    with engine.connect() as connection:
        try:
            # Call the stored procedure
            connection.execute(text("CALL adjustTables()"))

            # Commit changes
            connection.commit()
            print("Stored procedure executed successfully.")

        except Exception as err:
            print(f"Error: {err}")
            connection.rollback()

# def adjstTables():
#     sqlStr = f"update `ai_params` a inner join (select DataType, Max(`AI_ID`) AI_ID from ai_params group by `DataType`) b on a.`AI_ID` = b.`AI_ID` set `newParsed`= 1"
#     execute_sql_command(sqlStr)
#     sqlStr = f"update `ai_params` set `forestScore` = calc_confusion_matrix_str(`forestMatrix`), `xgScore` = calc_confusion_matrix_str(`xgMatrix`) where `newParsed`= 1"
#     execute_sql_command(sqlStr)
#     sqlStr = f"update `ai_predict` a inner join ai_params b on a.`dataType`=b.`dataType` and b.newParsed=1 set a.fscore = b.forestScore, a.xgscore = b.xgScore"
#     execute_sql_command(sqlStr)

# Main function to execute the script
def main(datatype, loading_path, startdate, enddate, online=0, trainType = 'a', dbDataType=None):
    ex_dataType = datatype + '_' + trainType 
    model_name = f'forest'
    predict_once(startdate, enddate, model_name, loading_path, datatype, online, trainType, dbDataType)
    #model_name = f'xgboost_model'
    model_name = f'xgboost'
    predict_once(startdate, enddate, model_name, loading_path, datatype, online, trainType, dbDataType)
    
    # if len(sys.argv) >= 5:
    #     #end this program
    #     sys.exit()
    print (f"{ex_dataType}: {model_name} Prediction completed.")




# deviation or amt
if __name__ == "__main__":
    current_date = datetime.now().strftime('%Y-%m-%d')
    sqlStr = f"delete from `ai_predict` where dataType in ('amt', 'pavr', 'zhu', 'bool', 'ivst', 'quan', 'gdn', 'ych', 'xin') "    
    # sqlStr = f"delete from `ai_predict` where `stockDate` = CURRENT_DATE "
    execute_sql_command(sqlStr)
    
    sqlStr = f"update `ai_params` set `forestScore`= calc_confusion_matrix_str(`forestMatrix`), `xgScore` = calc_confusion_matrix_str(`xgMatrix`)"
    execute_sql_command(sqlStr)
    
    ##################################################
    # main('RFR', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')
    # main('RFR', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    # main('RFR', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')
    
    # main('apz', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')
    # main('apz', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    # main('apz', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')
    
    # main('ivst', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'd')     
    # main('quan', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'd') 
    # main('bool', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'd')
    # main('ych', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'd')

    # main('amt', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')
    # main('amt', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    # main('amt', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')
    
    # main('zhu', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')
    # main('zhu', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    # main('zhu', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')

    # main('pavr', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')  
    # main('pavr', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')  
    # main('pavr', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')  

    # main('gdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')
    # main('gdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    # main('gdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')

    # main('xin', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a') 
    # main('xin', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    # main('xin', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')        
    # ##---------------------------------------------------------------------------------
 
    ###########################################
    main('ych', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'd')    
    main('ivst', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'd')     
    main('quan', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'd') 
    main('bool', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'd')    

    main('RFR', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')
    main('RFR', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    main('RFR', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')

    main('apz', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')
    main('apz', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    main('apz', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')

    main('amt', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')
    main('amt', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    main('amt', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')
    
    main('zhu', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')
    main('zhu', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    main('zhu', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')

    main('pavr', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')  
    main('pavr', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')  
    main('pavr', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')  

    main('gdn', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a')
    main('gdn', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    main('gdn', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')

    main('xin', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'a') 
    main('xin', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'b')
    main('xin', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0, 'c')        
    
    ###########################################################
    call_adjust_tables()
    sqlStr = f"delete from `ai_predict` where dataType in ('ai', 'ai2d', 'ai3d', 'ai4d', 'ai5d', 'ai6d', 'aiGdn', 'aiGdn2','aiL5', 'aiYch') "    
    # sqlStr = f"delete from `ai_predict` where `stockDate` = CURRENT_DATE "
    execute_sql_command(sqlStr)
