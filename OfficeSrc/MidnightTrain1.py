from sqlalchemy import create_engine, text
import pandas as pd
import pickle
import sys
import os
from datetime import datetime

# Database configuration
db_config = {
    "host": "127.0.0.1",
    "port": 3306,  # Corrected port number
    "user": "root",
    "password": "",
    "database": "sst",
    "charset": "utf8"
}

# Create SQLAlchemy engine
engine = create_engine(f"mysql+pymysql://{db_config['user']}:{db_config['password']}@{db_config['host']}/{db_config['database']}")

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
    threshold_query = f"SELECT `forestthreshold`, `xgthreshold`, dlthreshold FROM `ai_params` WHERE `DataType`='{dataType}' ORDER BY `stockDate` LIMIT 1;"
    thresholds = pd.read_sql(threshold_query, engine).iloc[0]
    return thresholds['forestthreshold'], thresholds['xgthreshold'], thresholds['dlthreshold']

def execute_sql_command(sqlStr):
    # Execute the SQL command
    with engine.connect() as connection:
        connection.execute(text(sqlStr))
        # print(f"Executed SQL command: {sqlStr}")

# Function to fetch data from the database with date as a parameter
# Function to fetch data from the database with date as a parameter
def fetch_data(engine, startdate, enddate, online=0, datatype='amt'):
    query = """
    SELECT b.stockid, a.alertDate AS stockDate, 
        a.`maxPAR` maxPAR, a.`maxAmt` maxAmt, a.posAmtCnt - a.negAmtCnt amtDiff, 		
        a.paRatePosCnt - a.paRateNegCnt zhuDiff,
        (a.`panVol50CntPos` * 3 + a.`panVol5CntPos` - a.`panVol50CntNeg` * 3 - a.`panVol5CntNeg`) S0zhujin,
		
        a.maxP5VR,           
        priceRate(g.StockPrice, g.MA5) guai5 , priceRate(g.StockPrice, g.MA10) guai10,
        priceRate(g.StockPrice, g.MA20) guai20 , priceRate(g.StockPrice, g.MASeason) guai60,
		
        if(g.kShadow < -99, 0,g.kShadow) gkShadow, g.lastVolRate glastVolRate, g.avg5VolRate gavg5VolRate,  
		if(h.kShadow < -99, 0,h.kShadow) hkShadow, h.lastVolRate hlastVolRate, h.avg5VolRate havg5VolRate,
		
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
		
        `crossedLines`(`g`.`StockPrice`,`g`.`lastPrice`,`g`.`MA5`,`g`.`MA10`,`g`.`MA20`) gCrossedLines,
        `crossedLines`(`h`.`StockPrice`,`h`.`lastPrice`,`h`.`MA5`,`h`.`MA10`,`h`.`MA20`) hCrossedLines,
		
        g.`EndShadow5` gEndShadow5 , h.`EndShadow5` hEndShadow5,
        if(g.MACDNote > '' or h.MACDNote > '', 1, 0) MACDNote, """

    if(online == 0): 
        query = query + """ b.jumpKong bjumpKong """
    else:
        query = query + """jumpKong(b.OpenPriec, b.onTimePrice, g.OpenPriec, g.StockPrice) bjumpKong """

    query = query + """    
        , g.jumpKong gjumpKong,  h.jumpKong hjumpKong , 
        case b.StockType when '上市' then (`TSEUP`/`TSEUP`+`TSEDN`) 
        when '上櫃' then (`OTCUP`/`OTCUP`+`OTCDN`) 
        when '興櫃' then (`XINUP`/`XINUP`+`XINDN`) 
        else 0.5 end dapanrate     
    """

    if(online == 0):
        query = query + """
        FROM `alertlist` a 
        INNER JOIN tradeData b ON a.stockid = b.stockid AND a.alertDate = b.TransDate  
        INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate 
        INNER JOIN tradeData h ON h.stockid = a.stockid AND h.TransDate = g.lastDate
        inner join dapan x on x.dapanDate = b.transDate
        """
    else:
        query = query + """
        FROM `alertlist` a 
        INNER JOIN investbase b ON a.stockid = b.stockid AND a.alertDate = b.recDate   
        INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate 
        INNER JOIN tradeData h ON h.stockid = a.stockid AND h.TransDate = g.lastDate
        inner join dapan x on x.dapanDate = b.recDate
        """
    if(datatype == 'zhu'):
        query = query + """
         where 
         PriceRate(g.StockPrice, g.MA5) <= 6  and a.maxAmt >= 3
         and a.posAmtCnt - a.negAmtCnt >= 2 
         and (g.lastVolRate <= 0.7 or g.avg5VolRate <= 0.7) 
         and g.stockDiffRate <= 2 and b.stocktype <> '興櫃'  
         having S0zhujin >= 3
        """
    elif(datatype == 'pavr'):
        query = query + """
         where  
         a.maxPAR >= 60 and a.maxamt >=2 
         and (g.stockDiffRate <= 2.5 )
         and b.stocktype <> '興櫃'  
        """
    elif(datatype == 'xin'):
        query = query + """
         where 
         (a.maxAmt >= 3 ) and ( a.maxPAR >= 5) and b.stocktype = '興櫃'  
         and a.posAmtCnt - a.negAmtCnt >= 1 
         and g.stockDiffRate <= 2.5
        """   
    elif(datatype == 'ivst'):
        query = query + """
         where 
         ( g.InvestAmt + h.InvestAmt )/g.vol > 0.04  and g.InvestAmt > h.InvestAmt  and 
         (a.maxamt >= 3 or a.maxPAR >= 20) 
        """               
    elif(datatype == 'bool'):
        query = query + """
         where g.stockDiffRate <= 3 and a.maxAmt >= 3.5 
         and (g.boolinPosition like '%布林上軌%' or h.boolinPosition like '%布林上軌%') 
        """   
    elif(datatype == 'quan'):
        query = query + """
        where 
         (g.quanziRate > 12 or h.quanziRate >= 12 )  and (a.maxamt >= 5 or a.maxPAR >= 40)
         and (a.posAmtCnt - a.negAmtCnt) >= 1 and g.stockDiffRate <= 2 
         and b.stocktype <> '興櫃' 
        """       
    elif(datatype == 'gdn'):
        query = query + """
         where """; 
        if(online == 0):
            query = query + """
                (PriceRate(b.StockPrice, b.lastPrice) + g.stockDiffRate >= 5  
                or PriceRate(b.StockPrice, b.lastPrice) > 4) """
        else:
            query = query + """
                (PriceRate(b.ontimePrice, b.lastPrice) + g.stockDiffRate >= 5  
                or PriceRate(b.ontimePrice, b.lastPrice) > 4) """

        query = query + """and b.panVol5CntNeg >= 1 
          having ( guai5 >= 3 or guai10 >= 3 ) 
        """
                   
    else :   #amt
        query = query + """
        where 
         (a.maxAmt >= 3.5 ) and ( a.maxPAR >= 8) and (a.posAmtCnt  - a.negAmtCnt >= 1) 
         and PriceRate(g.StockPrice, g.MA5) <= 6 and (a.pApRatePosCnt - pApRateNegCnt) >= 1  
         and (g.stockDiffRate <= 2 )
         and b.stocktype <> '興櫃'   
         having bOenpRrice > 0 and S0zhujin >= 3     
        """

    if((datatype == 'ai' or datatype == 'ai2d' ) and online == 1):
        query = """
        SELECT a.stockid, a.recDate stockDate, 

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

        FROM investbase a 

        LEFT JOIN `ai_predict` b ON a.recDate = b.stockDate AND b.`StockID` = a.StockID 
        AND b.dataType = 'amt' 
        # and b.xgboostPredict > 2 
        
        LEFT JOIN `ai_predict` c ON a.recDate = c.stockDate AND c.`StockID` = a.StockID 
        AND c.dataType = 'pavr' 
        # and c.xgboostPredict >= 1 and c.forestPredict >=1 

        LEFT JOIN `ai_predict` d ON a.recDate = d.stockDate AND d.`StockID` = a.StockID 
        AND d.dataType = 'zhu' 
        # and d.xgboostPredict + d.forestPredict >= 3 

        LEFT JOIN `ai_predict` e ON a.recDate = e.stockDate AND e.`StockID` = a.StockID 
        # AND e.dataType = 'bool' and e.xgboostPredict > 1 

        LEFT JOIN `ai_predict` f ON a.recDate = f.stockDate AND f.`StockID` = a.StockID 
        AND f.dataType = 'ivst' 
        # and f.xgboostPredict + f.forestPredict > 15 

        LEFT JOIN `ai_predict` i ON a.recDate = i.stockDate AND i.`StockID` = a.StockID 
        AND i.dataType = 'quan' 
        # and i.xgboostPredict >= 20   
                   
        inner join `alertList` g on a.recDate = g.alertDate and g.`StockID` = a.StockID
        inner join dapan x on x.dapanDate = a.recDate """
        if (datatype == 'ai2d'):
            query = query + """ Where RFR(a.instantRise,a.messRise,a.instantFall,a.messFall) > 1 """

        query = query + """having (amt_forest +amt_xg +  
        + zhu_forest + zhu_xg + bool_forest + bool_xg + ivst_forest + ivst_xg + 
        pavr_forest + pavr_xg + quan_forest + quan_xg) > 0   
        """ 
    elif((datatype == 'ai' or datatype == 'ai2d' )and online == 0):
        query = """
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
               
        inner join `alertList` g on g.alertDate = a.transDate and g.`StockID` = a.StockID
        inner join dapan x on x.dapanDate = a.transDate"""

        if (datatype == 'ai2d'):
            query = query + """ Where RFR(a.instantRise,a.messRise,a.instantFall,a.messFall) > 1 """

        query = query + """ having (amt_forest +amt_xg +  
        + zhu_forest + zhu_xg + bool_forest + bool_xg + ivst_forest + ivst_xg + 
        pavr_forest + pavr_xg + quan_forest + quan_xg) > 0   
        """        

    elif(datatype == 'aiGdn' and online == 0):
        query = """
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

        # a 明天(預測日),  其他:今天 b:amt, c:pavr, d:zhu, e:bool, f:ivst, i:quan, j:gdn 
        FROM tradeData a 
        
        LEFT JOIN `ai_predict` b ON a.transDate = b.stockDate AND b.`StockID` = a.StockID 
        AND b.dataType = 'amt' 
        
        LEFT JOIN `ai_predict` c ON a.transDate = c.stockDate AND c.`StockID` = a.StockID 
        AND c.dataType = 'pavr' 

        LEFT JOIN `ai_predict` d ON a.transDate = d.stockDate AND d.`StockID` = a.StockID 
        AND d.dataType = 'zhu' 

        LEFT JOIN `ai_predict` e ON a.transDate = e.stockDate AND e.`StockID` = a.StockID 
        AND e.dataType = 'bool' 

        LEFT JOIN `ai_predict` f ON a.transDate = f.stockDate AND f.`StockID` = a.StockID 
        AND f.dataType = 'ivst' 

        LEFT JOIN `ai_predict` i ON a.transDate = i.stockDate AND i.`StockID` = a.StockID 
        AND i.dataType = 'quan' 
		
		LEFT JOIN `ai_predict` j ON a.transDate = j.stockDate AND j.`StockID` = a.StockID 
        AND (j.dataType = 'gdn' or j.dataType = 'myGdn')
		# and i.xgboostPredict > 20 
               
        inner join `alertList` g on g.alertDate = a.transDate and g.`StockID` = a.StockID
        inner join dapan x on x.dapanDate = a.transDate 
		having gdn_forest >=1 or gdn_xg >= 1 
		order by a.`transDate`
        """    
    elif (datatype == 'aiGdn' and online == 1):
        query = """
        SELECT a.stockid, CURRENT_DATE stockDate, 
        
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
        FROM investBase a 
        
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
		
		LEFT JOIN `ai_predict` j ON a.transDate = j.stockDate AND j.`StockID` = a.StockID 
        AND (j.dataType = 'gdn' or j.dataType = 'myGdn')
		# and i.xgboostPredict > 20 
               
        inner join `alertList` g on g.alertDate = a.recDate and g.`StockID` = a.StockID
        inner join dapan x on x.dapanDate = a.recDate 
		having gdn_forest >=1 or gdn_xg >= 1 
        """  

    # # Debug statements
    # print(f"Executing query with startdate: {startdate}, enddate: {enddate}")
    # print(query)

    df = pd.read_sql(text(query), engine, params={'startdate': startdate, 'enddate': enddate})
    #print(f"{datatype}: Data fetched from the database. Rows fetched: {len(df)}")
    return df



# Function to prepare data for model prediction
def prepare_data(df, model):
    X_test = df.drop(['stockid', 'stockDate'], axis=1)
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
    return model.predict_proba(X_test)[:, 1] / float(threshold)

# Function to insert predictions into the database
def insert_update_predictions(engine, df, predictions, model_name, dataType, dbDataType=None):
    if dbDataType is None:
        dbDataType = dataType
    with engine.connect() as connection:
        for index, row in df.iterrows():
            stock_date = row['stockDate']
            stock_id = row['stockid']
            predict_value = predictions[index]

            if predict_value >= 1:
                sql = f"""
                INSERT INTO `ai_predict` (`stockDate`, `StockID`, `{model_name}Predict`, `dataType`)
                VALUES (:stock_date, :stock_id, :predict_value, :dataType)
                ON DUPLICATE KEY UPDATE `{model_name}Predict` = VALUES(`{model_name}Predict`), `dataType` = VALUES(`dataType`);
                """
                connection.execute(text(sql), {
                    'stock_date': stock_date,
                    'stock_id': stock_id,
                    'predict_value': predict_value, 
                    'dataType': dbDataType
                })

# Main function to predict once based on parameters
def predict_once(startdate, enddate, model_name, loading_path, datatype, online=0, dbDataType=None):
    #forest_threshold, xg_threshold = fetch_thresholds(engine, datatype)
    srcDataType = datatype
    if(datatype=='myGdn'):
        datatype = 'gdn'

    try:
        forest_threshold, xg_threshold, dl_threshold = fetch_thresholds(engine, datatype)
    except Exception as e:
        print(f"Error fetching thresholds: {e}")
        return
    thresholds = {'deep_learning': dl_threshold, 'forest': forest_threshold, 'xgboost': xg_threshold}

    if model_name not in thresholds or thresholds[model_name] == 0:
        print(f"Model '{model_name}' not found or threshold is zero.")
        return

    if(model_name == 'deep_learning'):
        model_file = f"{datatype}_{model_name}_model.keras"
    else:
        model_file = f"{datatype}_{model_name}_model.pkl"
    model = load_model(model_file, loading_path)

    if model is None:
        print(f"Error loading {model_file}: Model file '{model_file}' not found.")
        return


    df = fetch_data(engine, startdate, enddate, online, srcDataType)

    if df.empty:
        print(f"{datatype}:No data fetched from the database. ")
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

    predictions = make_predictions(model, X_test, thresholds[model_name])
    insert_update_predictions(engine, df, predictions, model_name, srcDataType, dbDataType)


def adjstTables():
    sqlStr = f"update `ai_params` a inner join (select DataType, Max(`AI_ID`) AI_ID from ai_params group by `DataType`) b on a.`AI_ID` = b.`AI_ID` set `newParsed`= 1"
    execute_sql_command(sqlStr)
    sqlStr = f"update `ai_params` set `forestScore` = calc_confusion_matrix_str(`forestMatrix`), `xgScore` = calc_confusion_matrix_str(`xgMatrix`) where `newParsed`= 1"
    execute_sql_command(sqlStr)
    sqlStr = f"update `ai_predict` a inner join ai_params b on a.`dataType`=b.`dataType` and b.newParsed=1 set a.fscore = b.forestScore, a.xgscore = b.xgScore"
    execute_sql_command(sqlStr)

# Main function to execute the script
def main(datytype, loading_path, startdate, enddate, online=0):
    # if len(sys.argv) >= 5:
    #     datytype = sys.argv[1]
    #     loading_path = sys.argv[2]
    #     startdate = sys.argv[3]
    #     enddate = sys.argv[4]
    #     online = int(sys.argv[5])

    #model_name = f'forest_model'
    # model_name = f'deep_learning'
    # predict_once(startdate, enddate, model_name, loading_path, datytype, online)
    #model_name = f'forest_model'
    model_name = f'forest'
    predict_once(startdate, enddate, model_name, loading_path, datytype, online)
    #model_name = f'xgboost_model'
    model_name = f'xgboost'
    predict_once(startdate, enddate, model_name, loading_path, datytype, online)
    
    # if len(sys.argv) >= 5:
    #     #end this program
    #     sys.exit()
    print (f"{datytype}: Prediction completed.")

# deviation or amt
if __name__ == "__main__":
    current_date = datetime.now().strftime('%Y-%m-%d')
    sqlStr = f"truncate table `ai_predict` "
    #sqlStr = f"delete from `ai_predict` where `stockDate` = CURRENT_DATE "
    execute_sql_command(sqlStr)
    current_date = datetime.now().strftime('%Y-%m-%d')    
    
    main('amt', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)
    main('bool', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)  
    main('ivst', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)      
    main('pavr', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)
    main('quan', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)     
    main('zhu', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)
    main('xin', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)

    main('gdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)
    # main('myGdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)
    adjstTables()
    ##############################    
    # main('amt', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)
    # main('bool', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)  
    # main('ivst', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)      
    # main('pavr', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)
    # main('quan', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)     
    # main('zhu', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)
    # main('xin', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)

    # main('gdn', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)
    # main('myGdn', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)
    adjstTables()
    
    