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
        
def fetch_end_sql(groupKey, stockdate, datatype='end', trainType='d'):
    command = f"""
		SELECT a.Log_ID , a.alertDate stockDate, a.stockid, 
         PriceRate(a.CurrPrice, a.lastPrice) StockDiffRate, 
		a.messRise + a.instantRise messINst_a , 
        a.messRise mess_a, a.instantRise instance_a, 
		
		y.messRise + y.instantRise messINst_y,  
		y.messRise mess_y, y.instantRise instance_y, 
		
        priceRate(a.OpenPriec, a.lastPrice) a_open, priceRate(y.OpenPriec, y.lastPrice) y_open, priceRate(y.HPrice, y.lastPrice) y_HR, priceRate(y.LPrice, y.lastPrice) y_LR, 
		
        priceRate(y.StockPrice,y.MA5 ) MA5, priceRate(y.StockPrice,y.MA10 ) MA10, priceRate(y.StockPrice,y.MA20 ) MA20,
		y.lastVolRate ylvolrate ,y.avg5VolRate y5volrate, 
		
		
		
		b.maxAmt + ifnull(c.maxAmt,0) amt , b.maxPAR + ifnull(c.maxPar,0) MPar, 
		
		b.panVol5CntPos+ 3* b.panVol50CntPos zhu, 		
		b.maxAmt bmaxAmt , b.maxPAR bMaxOar, 
		
		ifnull(c.panVol5CntPos,0) + 3* ifnull(c.panVol50CntPos,0) c_zhu, 
		
		c.maxAmt cmaxAmt , 
		c.maxPAR cMaxOar, 
		
        ifnull(c.panVol5CntPos,0) + 3* ifnull(c.panVol50CntPos,0) + b.panVol5CntPos+ 3* b.panVol50CntPos allZhu  

		FROM `alertLog` a 
		inner join alertList b on a.stockid = b.stockid and a.alertDate = b.alertDate 
		left join alertList c on a.stockid = c.stockid and a.lastDate = c.alertDate 
		inner join tradedata x on x.lastDate = a.alertDate and x.StockID=a.stockid 
		inner join tradedata y on a.lastDate = y.TransDate and y.StockID=a.stockid 
		where a.alertDate = '{stockdate}';	
        """
    return command  


def fetch_sql(groupKey, online=0, datatype='amt', trainType='a'):
    command = """
    SELECT b.stockid, a.alertDate AS stockDate, 
        a.`maxPAR` maxPAR, a.`maxAmt` maxAmt, a.posAmtCnt - a.negAmtCnt amtDiff, 		
        a.paRatePosCnt - a.paRateNegCnt zhuDiff,
        (a.`panVol50CntPos` * 3 + a.`panVol5CntPos` - a.`panVol50CntNeg` * 3 - a.`panVol5CntNeg`) S0zhujin,
		
        priceRate(b.onTimePrice, b.lastPrice) as StockDiffRate,  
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

        IF(g.MACDNote > '' OR h.MACDNote > '', 1, 0) AS MACDNote """

    # Conditional logic for 'online' flag
    if online == 0: 
        command += """ , b.jumpKong AS bjumpKong """
    else:
        command += """ , jumpKong(b.OpenPriec, b.onTimePrice, g.OpenPriec, g.StockPrice) AS bjumpKong """

    command += """    
        , g.jumpKong AS gjumpKong, h.jumpKong AS hjumpKong, 
        CASE b.StockType 
            WHEN '上市' THEN (TSEUP / (TSEUP + TSEDN)) 
            WHEN '上櫃' THEN (OTCUP / (OTCUP + OTCDN)) 
            WHEN '興櫃' THEN (XINUP / (XINUP + XINDN)) 
            ELSE 0.5 
        END AS dapanrate
    """

    # Conditional joins based on 'online'
    if online == 0:
        command += """
        FROM alertlist a 
        INNER JOIN tradeData b ON a.stockid = b.stockid AND a.alertDate = b.TransDate  
        INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate 
        INNER JOIN tradeData h ON h.stockid = a.stockid AND h.TransDate = g.lastDate
        INNER JOIN dapan x ON x.dapanDate = b.transDate 
        """
    else:
        command += """
        FROM alertlist a 
        INNER JOIN investbase b ON a.stockid = b.stockid AND a.alertDate = b.recDate   
        INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate 
        INNER JOIN tradeData h ON h.stockid = a.stockid AND h.TransDate = g.lastDate
        INNER JOIN dapan x ON x.dapanDate = b.recDate
        """

    # Add conditions for 'trainType'
    if trainType == 'a': 
        command += """ AND (TSEUP + OTCUP) / (TSEDN + OTCDN) >= 1.2 """
    elif trainType == 'b':
        command += """ AND (TSEUP + OTCUP) / (TSEDN + OTCDN) >= 0.8 AND (TSEUP + OTCUP) / (TSEDN + OTCDN) < 1.2 """
    elif trainType == 'c':
        command += """ AND (TSEUP + OTCUP) / (TSEDN + OTCDN) < 0.8 """

    # Add conditions based on 'datatype'
    if datatype == 'myGdn':
        command += """
        INNER JOIN activestocks y ON y.stockid = a.stockid 
        WHERE 1 
        """
    elif(datatype == 'amt'):    
        command = command + """  where 
            (a.maxAmt >= 3.5 ) and ( a.maxPAR >= 8) and (a.posAmtCnt  - a.negAmtCnt >= 1) 
            and PriceRate(g.StockPrice, g.MA5) <= 6 and (a.pApRatePosCnt - pApRateNegCnt) >= 1  
            and (g.stockDiffRate <= 2 )
            and b.stocktype <> '興櫃'   
            having bOenpRrice > 0 and S0zhujin >= 3 
        """
    elif (datatype == 'bool'):
          command = command + """  where g.stockDiffRate <= 3 
         and a.maxAmt >= 3.5 
         and (g.boolinPosition like '%布林上軌%' or h.boolinPosition like '%布林上軌%') """
    elif (datatype == 'ivst'):
          command = command + """ where 
         ( g.InvestAmt + h.InvestAmt )/g.vol > 0.04  and g.InvestAmt > h.InvestAmt  and 
         (a.maxamt >= 3 or a.maxPAR >= 16) and g.stockDiffRate <= 2  """    
    elif (datatype == 'pavr'):
          command = command + """  where  
         a.maxPAR >= 60 and a.maxamt >=2 
         and (g.stockDiffRate <= 2.5 )
         and b.stocktype <> '興櫃'
         """     
    elif (datatype == 'quan'):
          command = command + """ where 
         (g.quanziRate > 12 or h.quanziRate >= 12 )  and (a.maxamt >= 5 or a.maxPAR >= 40)
         and (a.posAmtCnt - a.negAmtCnt) >= 1 and g.stockDiffRate <= 2 
         and b.stocktype <> '興櫃' """                          
    elif (datatype == 'xin'):
          command = command + """ where 
         (a.maxAmt >= 3  or  a.maxPAR >= 40) and b.stocktype = '興櫃'  
         and a.posAmtCnt - a.negAmtCnt >= 1 
         and g.stockDiffRate <= 2.5  """     
    elif (datatype == 'zhu'):
          command = command + """ where 
         PriceRate(g.StockPrice, g.MA5) <= 6  and a.maxAmt >= 3 
         and a.posAmtCnt - a.negAmtCnt >= 2 
         and g.stockDiffRate <= 3 and b.stocktype <> '興櫃'  
         having S0zhujin >= 3  """   
    elif(datatype=='gdn'):
        command = command + """
         where """
        if online == 0:
            command += """
            (PriceRate(b.StockPrice, b.lastPrice) + g.stockDiffRate >= 5  
            OR PriceRate(b.StockPrice, b.lastPrice) > 4) 
            """
        else:
            command += """
            (PriceRate(b.ontimePrice, b.lastPrice) + g.stockDiffRate >= 5  
            OR PriceRate(b.ontimePrice, b.lastPrice) > 4) 
            """
        command += """
          and b.panVol5CntNeg >= 1 
          having ( guai5 >= 3 or guai10 >= 3 )    
        """                              
    return command


# ai or ai2d
def fetch_ai_sql(groupKey, online=0, datatype='ai'):
    command = f"""
        SELECT a.stockid, a.recDate stockDate, 
        priceRate(a.onTimePrice, a.lastPrice) as StockDiffRate,
        IFNULL(b.`forestPredict`, 0) AS amt_forest, IFNULL(b.`xgboostPredict`, 0) AS amt_xg, 
        IFNULL(b.`fscore`, 0) * IFNULL(b.`forestPredict`, 0) + IFNULL(c.`xgscore`, 0) * IFNULL(b.`xgboostPredict`, 0) AS amt_score, 
        IFNULL(c.`forestPredict`, 0) AS pavr_forest, IFNULL(c.`xgboostPredict`, 0) AS pavr_xg, 
        IFNULL(c.`forestPredict`, 0) * IFNULL(c.`fscore`, 0) + IFNULL(c.`xgboostPredict`, 0) * IFNULL(c.`xgscore`, 0) AS pavr_score, 
        IFNULL(d.`forestPredict`, 0) AS zhu_forest, IFNULL(d.`xgboostPredict`, 0) AS zhu_xg, 
        IFNULL(d.`forestPredict`, 0) * IFNULL(d.`fscore`, 0) + IFNULL(d.`xgboostPredict`, 0) * IFNULL(d.`xgscore`, 0) AS zhu_score, 
        IFNULL(e.`forestPredict`, 0) AS bool_forest, IFNULL(e.`xgboostPredict`, 0) AS bool_xg,
        IFNULL(e.`forestPredict`, 0) * IFNULL(e.`fscore`, 0) + IFNULL(e.`xgboostPredict`, 0) * IFNULL(e.`xgscore`, 0) AS bool_score,
        IFNULL(f.`forestPredict`, 0) AS ivst_forest, IFNULL(f.`xgboostPredict`, 0) AS ivst_xg,  
        IFNULL(f.`forestPredict`, 0) * IFNULL(f.`fscore`, 0) + IFNULL(f.`xgboostPredict`, 0) * IFNULL(f.`xgscore`, 0) AS ivst_score,
        IFNULL(i.`forestPredict`, 0) AS quan_forest, IFNULL(i.`xgboostPredict`, 0) AS quan_xg, 
        IFNULL(i.`forestPredict`, 0) * IFNULL(i.`fscore`, 0) + IFNULL(i.`xgboostPredict`, 0) + IFNULL(i.`xgscore`, 0) AS quan_score, 
        g.`maxAmt` maxAmt,
        g.posAmtCnt - g.negAmtCnt amtDiff,
        g.paRatePosCnt - g.paRateNegCnt zhuDiff,
        (g.`panVol50CntPos` * 3 + g.`panVol5CntPos` - g.`panVol50CntNeg` * 3 - g.`panVol5CntNeg`) S0zhujin, 
        CASE a.StockType 
            WHEN '上市' THEN (`TSEUP`/(`TSEUP`+`TSEDN`)) 
            WHEN '上櫃' THEN (`OTCUP`/(`OTCUP`+`OTCDN`)) 
            WHEN '興櫃' THEN (`XINUP`/(`XINUP`+`XINDN`)) 
            ELSE 0.5 
        END dapanrate 
        FROM investbase a 
        LEFT JOIN ai_predict_ontime b ON b.StockID = a.StockID 
        AND b.dataType = 'amt' and b.groupKey = '{groupKey}' """
    if datatype == 'ai2d':
        command += """
            AND b.xgboostPredict > 2 
        """
    command += f"""       
        LEFT JOIN ai_predict_ontime c ON c.StockID = a.StockID 
        AND c.dataType = 'pavr' and c.groupKey = '{groupKey}' """
    if datatype == 'ai2d':
        command += """
           AND c.xgboostPredict >= 1 AND c.forestPredict >= 1  
        """
    command += f""" 
        LEFT JOIN ai_predict_ontime d ON d.StockID = a.StockID 
        AND d.dataType = 'zhu' and d.groupKey = '{groupKey}' """
    if datatype == 'ai2d':
        command += """
           AND d.xgboostPredict + d.forestPredict > 3   
        """
    command += f""" 
        LEFT JOIN ai_predict_ontime e ON e.StockID = a.StockID 
        AND e.dataType = 'bool' and e.groupKey = '{groupKey}' """
    if datatype == 'ai2d':
        command += """
           AND e.xgboostPredict + e.forestPredict > 2  
        """
    command += f""" 
        LEFT JOIN ai_predict_ontime f ON f.StockID = a.StockID 
        AND f.dataType = 'ivst' and f.groupKey = '{groupKey}' """
    if datatype == 'ai2d':
        command += """
           AND f.xgboostPredict + f.forestPredict > 15  
        """
    command += f""" 
        LEFT JOIN ai_predict_ontime i ON i.StockID = a.StockID 
        AND i.dataType = 'quan' and i.groupKey = '{groupKey}' """
    if datatype == 'ai2d':
        command += """
           AND i.xgboostPredict > 20  
        """
    if datatype == 'aiGdn' or datatype == 'aiGdn2':
        command += f"""
            LEFT JOIN ai_predict_ontime j ON j.StockID = a.StockID 
            AND j.dataType = 'gdn' and j.groupKey = '{groupKey}'
        """
    command += """           
        Left JOIN alertList g ON g.alertDate = a.recDate AND g.StockID = a.StockID
        INNER JOIN dapan x ON x.dapanDate = a.recDate 
        INNER JOIN tradeData z ON z.transDate = a.lastDate AND z.StockID = a.StockID 
    """
    if datatype != 'ai3d':
        command += f"""
        WHERE  
        (IFNULL(b.forestPredict, 0) + IFNULL(b.xgboostPredict, 0) + IFNULL(d.forestPredict, 0) + IFNULL(d.xgboostPredict, 0) +
        IFNULL(e.forestPredict, 0) + IFNULL(e.xgboostPredict, 0) + IFNULL(f.forestPredict, 0) + IFNULL(f.xgboostPredict, 0) +
        IFNULL(c.forestPredict, 0) + IFNULL(c.xgboostPredict, 0) + IFNULL(i.forestPredict, 0) + IFNULL(i.xgboostPredict, 0)) >= 1
        """
    else:
        command += f"""
        WHERE  
        ((b.dataType = 'pavr' AND (b.xgboostPredict + b.forestPredict) >= 2.8) OR
        (d.dataType = 'zhu' AND d.xgboostPredict > 7) OR
        (e.dataType = 'bool' AND e.xgboostPredict >= 1.18) OR
        (f.dataType = 'ivst' AND f.xgboostPredict > 7) OR
        (i.dataType = 'quan' AND i.xgboostPredict > 20) OR
        (b.dataType = 'amt' AND b.xgboostPredict > 5))
        """
    if datatype == 'ai4d':
        command += """ AND priceRate(a.ontimePrice, a.lastPrice) >= 4 """

    command += """ HAVING (amt_forest + amt_xg + zhu_forest + zhu_xg + bool_forest + bool_xg + ivst_forest + ivst_xg + pavr_forest + pavr_xg + quan_forest + quan_xg) > 0 """
    return command


def fetch_aigdn_sql(groupKey, online=0, datatype='aiGdn'):   
    command = f"""
        SELECT a.stockid,  a.StockDate stockDate, priceRate(z.onTimePrice, 
        z.lastPrice) as StockDiffRate, 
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
        IFNULL(j.`forestPredict`, 0) * IFNULL(j.`fscore`, 0) * IFNULL(j.`xgboostPredict`, 0) +  IFNULL(j.`xgscore`, 0) AS gdn_score  		
  
        , g.`maxAmt` maxAmt
        , g.posAmtCnt - g.negAmtCnt amtDiff
        , g.paRatePosCnt - g.paRateNegCnt zhuDiff
        ,(g.`panVol50CntPos` * 3 + g.`panVol5CntPos` - g.`panVol50CntNeg` * 3 - g.`panVol5CntNeg`) S0zhujin, 
        case z.StockType when '上市' then (`TSEUP`/(`TSEUP`+`TSEDN`)) 
        when '上櫃' then (`OTCUP`/(`OTCUP`+`OTCDN`)) 
        when '興櫃' then (`XINUP`/(`XINUP`+`XINDN`)) 
        else 0.5 end dapanrate 

        
        # a 明天(預測日)， 其他:今天 b:amt, c:pavr, d:zhu, e:bool, f:ivst, i:quan, j:gdn 
        FROM ai_predict_ontime a 
        inner join investbase z on a.stockId = z.stockid and a.stockDate=z.recDate 
		
        LEFT JOIN `ai_predict_ontime` b ON a.stockDate = b.stockDate AND b.`StockID` = a.StockID 
        AND b.dataType = 'amt' and b.groupKey = '{groupKey}'
        
        LEFT JOIN `ai_predict_ontime` c ON a.stockDate = c.stockDate AND c.`StockID` = a.StockID 
        AND c.dataType = 'pavr' and c.groupKey = '{groupKey}'

        LEFT JOIN `ai_predict_ontime` d ON a.stockDate = d.stockDate AND d.`StockID` = a.StockID 
        AND d.dataType = 'zhu' and d.groupKey = '{groupKey}'

        LEFT JOIN `ai_predict_ontime` e ON a.stockDate = e.stockDate AND e.`StockID` = a.StockID 
        AND e.dataType = 'bool' and e.groupKey = '{groupKey}'

        LEFT JOIN `ai_predict_ontime` f ON a.stockDate = f.stockDate AND f.`StockID` = a.StockID 
        AND f.dataType = 'ivst' and f.groupKey = '{groupKey}'

        LEFT JOIN `ai_predict_ontime` i ON a.stockDate = i.stockDate AND i.`StockID` = a.StockID 
        AND i.dataType = 'quan' and i.groupKey = '{groupKey}'
		
		LEFT JOIN `ai_predict_ontime` j ON a.stockDate = j.stockDate AND j.`StockID` = a.StockID 
        AND j.dataType = 'gdn' and j.groupKey = '{groupKey}'
		# and i.xgboostPredict > 20 
               
        left join `alertList` g on g.alertDate = a.stockDate and g.`StockID` = a.StockID
        inner join dapan x on x.dapanDate = a.stockDate 
		where a.dataType = 'gdn' and a.groupKey = '{groupKey}' 
		order by a.`stockDate`
        """
    return command     

def fetch_ai5d_sql(groupKey, online=0, datatype='ai5d'):   
    if(datatype=='ai5d'):    
        command = f"""
        SELECT a.stockid,  a.StockDate stockDate, priceRate(z.onTimePrice, 
        z.lastPrice) as StockDiffRate, 
        IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
        IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
        IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
        IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
        IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
        priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), priceRate(h.StockPrice, h.MA20) , 
        priceRate(h.StockPrice,h.MASeason), if(h.EPS is null, 0,1 ), h.turnoverRate 
        FROM `ai_predict_ontime` a 
        LEFT JOIN ai_predict_ontime c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.groupKey = '{groupKey}' 
        LEFT JOIN ai_predict_ontime d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.groupKey = '{groupKey}' 
        LEFT JOIN ai_predict_ontime e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.groupKey = '{groupKey}' 
        LEFT JOIN ai_predict_ontime f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d'  and f.groupKey = '{groupKey}' 
        LEFT JOIN ai_predict_ontime g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.groupKey = '{groupKey}' 
        Inner Join investBase z on a.stockid = z.stockid and a.stockDate = z.recDate  
        Inner Join tradeData h on h.stockid = a.stockid and h.transDate = z.lastDate 
        WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2') and a.groupKey = '{groupKey}'  
        """
    elif(datatype=='ai6d'):
        command = f"""
                SELECT  a.stockid,  a.StockDate stockDate, priceRate(z.onTimePrice, 
                z.lastPrice) as StockDiffRate,
                IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
                IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
                IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
                IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
                IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
                IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
                priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
                priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
                if(h.EPS is null, 0,1 ) , h.turnoverRate , b.d0 , 
                (i.vol/i.Mv5) mv5R,  (i.vol/i.Mv14) mv14R,  (i.vol/i.Mv35) mv35R 
                
                FROM `ai_predict_ontime` a 
                LEFT JOIN ai_predict_ontime c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.groupKey = '{groupKey}' 
                LEFT JOIN ai_predict_ontime d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.groupKey = '{groupKey}' 
                LEFT JOIN ai_predict_ontime e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.groupKey = '{groupKey}' 
                LEFT JOIN ai_predict_ontime f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.groupKey = '{groupKey}' 
                LEFT JOIN ai_predict_ontime g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.groupKey = '{groupKey}' 
                LEFT JOIN ai_predict_ontime k ON a.`AI_ID`=g.`AI_ID` AND k.dataType = 'aiGdn' and k.groupKey = '{groupKey}' 
                INNER JOIN ai5days b ON a.stockid = b.stockid AND a.stockDate = b.stockDate 
                Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.d0Date 
                inner join stock60days i on i.stockid = a.stockid and i.stockDate = b.d0Date 
                Inner Join investBase z on a.stockid = z.stockid and a.stockDate = z.recDate  
                WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'aiGdn') and a.groupKey = '{groupKey}'
                ORDER BY a.stockDate, a.stockid;      
            """  
    elif(datatype=='aiontime'):
        command = f"""
 	SELECT
		a.stockid,
		a.StockDate stockDate,
		0 StockDiffRate,
		lastPrice d0,
		a.`onTimeRate`,
		IFNULL(MAX(a.`forestPredict`),
		0) AS maxf,
		IFNULL(MAX(a.`xgboostPredict`),
		0) AS maxx,
		CASE WHEN SUM(
			CASE WHEN a.forestPredict > 0 THEN 1 ELSE 0
		END
	) > 0 THEN MIN(
		CASE WHEN a.forestPredict > 0 THEN a.forestPredict ELSE NULL
	END
	) ELSE 0
	END AS minf,
	CASE WHEN SUM(
		CASE WHEN a.xgboostPredict > 0 THEN 1 ELSE 0
	END
	) > 0 THEN MIN(
		CASE WHEN a.xgboostPredict > 0 THEN a.xgboostPredict ELSE NULL
	END
	) ELSE 0
	END AS minx,
	IFNULL(c.cmaxf, 0) AS cmaxf,
	IFNULL(c.cmaxx, 0) AS cmaxx,
	c.cminf,
	c.cminx,
	IFNULL(d.dmaxf, 0) AS dmaxf,
	IFNULL(d.dmaxx, 0) AS dmaxx,
	d.dminf,
	d.dminx,
	IFNULL(e.emaxf, 0) AS emaxf,
	IFNULL(e.emaxx, 0) AS emaxx,
	e.eminf,
	e.eminx,
	IFNULL(f.fmaxf, 0) AS fmaxf,
	IFNULL(f.fmaxx, 0) AS fmaxx,
	f.fminf,
	f.fminx,
	IFNULL(g.gmaxf, 0) AS gmaxf,
	IFNULL(g.gmaxx, 0) AS gmaxx,
	g.gminf,
	g.gminx,
	(X.TSEUP + X.OTCUP) /(X.TSEDN + X.OTCDN) dapan
	FROM
		`ai_predict_ontime` a
	INNER JOIN investBase b ON
		a.stockid = b.stockid AND a.stockDate = b.recDate
	INNER JOIN dapan X ON
		X.dapanDate = a.stockDate
	LEFT JOIN(
		SELECT stockDate,
			`StockID`,
			`onTimeRate`,
			IFNULL(MAX(`forestPredict`),
			0) AS cmaxf,
			IFNULL(MAX(`xgboostPredict`),
			0) AS cmaxx,
			CASE WHEN SUM(
				CASE WHEN `forestPredict` > 0 THEN 1 ELSE 0
			END
	) > 0 THEN MIN(
		CASE WHEN `forestPredict` > 0 THEN `forestPredict` ELSE NULL
	END
	) ELSE 0
	END AS cminf,
	CASE WHEN SUM(
		CASE WHEN `xgboostPredict` > 0 THEN 1 ELSE 0
	END
	) > 0 THEN MIN(
		CASE WHEN `xgboostPredict` > 0 THEN `xgboostPredict` ELSE NULL
	END
	) ELSE 0
	END AS cminx
	FROM
		`ai_predict_ontime`
	WHERE
		dataType = 'ai4d'
	GROUP BY
		stockDate,
		stockid
	) c
	ON
		a.stockid = c.stockid AND a.stockDate = c.stockDate
	LEFT JOIN(
		SELECT stockDate,
			`StockID`,
			`onTimeRate`,
			IFNULL(MAX(`forestPredict`),
			0) AS dmaxf,
			IFNULL(MAX(`xgboostPredict`),
			0) AS dmaxx,
			CASE WHEN SUM(
				CASE WHEN `forestPredict` > 0 THEN 1 ELSE 0
			END
	) > 0 THEN MIN(
		CASE WHEN `forestPredict` > 0 THEN `forestPredict` ELSE NULL
	END
	) ELSE 0
	END AS dminf,
	CASE WHEN SUM(
		CASE WHEN `xgboostPredict` > 0 THEN 1 ELSE 0
	END
	) > 0 THEN MIN(
		CASE WHEN `xgboostPredict` > 0 THEN `xgboostPredict` ELSE NULL
	END
	) ELSE 0
	END AS dminx
	FROM
		`ai_predict_ontime`
	WHERE
		dataType = 'ai'
	GROUP BY
		stockDate,
		stockid
	) d
	ON
		a.stockid = d.stockid AND a.stockDate = d.stockDate
	LEFT JOIN(
		SELECT stockDate,
			`StockID`,
			`onTimeRate`,
			IFNULL(MAX(`forestPredict`),
			0) AS emaxf,
			IFNULL(MAX(`xgboostPredict`),
			0) AS emaxx,
			CASE WHEN SUM(
				CASE WHEN `forestPredict` > 0 THEN 1 ELSE 0
			END
	) > 0 THEN MIN(
		CASE WHEN `forestPredict` > 0 THEN `forestPredict` ELSE NULL
	END
	) ELSE 0
	END AS eminf,
	CASE WHEN SUM(
		CASE WHEN `xgboostPredict` > 0 THEN 1 ELSE 0
	END
	) > 0 THEN MIN(
		CASE WHEN `xgboostPredict` > 0 THEN `xgboostPredict` ELSE NULL
	END
	) ELSE 0
	END AS eminx
	FROM
		`ai_predict_ontime`
	WHERE
		dataType = 'ai2d'
	GROUP BY
		stockDate,
		stockid
	) e
	ON
		a.stockid = e.stockid AND a.stockDate = e.stockDate
	LEFT JOIN(
		SELECT stockDate,
			`StockID`,
			`onTimeRate`,
			IFNULL(MAX(`forestPredict`),
			0) AS fmaxf,
			IFNULL(MAX(`xgboostPredict`),
			0) AS fmaxx,
			CASE WHEN SUM(
				CASE WHEN `forestPredict` > 0 THEN 1 ELSE 0
			END
	) > 0 THEN MIN(
		CASE WHEN `forestPredict` > 0 THEN `forestPredict` ELSE NULL
	END
	) ELSE 0
	END AS fminf,
	CASE WHEN SUM(
		CASE WHEN `xgboostPredict` > 0 THEN 1 ELSE 0
	END
	) > 0 THEN MIN(
		CASE WHEN `xgboostPredict` > 0 THEN `xgboostPredict` ELSE NULL
	END
	) ELSE 0
	END AS fminx
	FROM
		`ai_predict_ontime`
	WHERE
		dataType = 'aigdn2'
	GROUP BY
		stockDate,
		stockid
	) f
	ON
		a.stockid = f.stockid AND a.stockDate = f.stockDate
	LEFT JOIN(
		SELECT stockDate,
			`StockID`,
			`onTimeRate`,
			IFNULL(MAX(`forestPredict`),
			0) AS gmaxf,
			IFNULL(MAX(`xgboostPredict`),
			0) AS gmaxx,
			CASE WHEN SUM(
				CASE WHEN `forestPredict` > 0 THEN 1 ELSE 0
			END
	) > 0 THEN MIN(
		CASE WHEN `forestPredict` > 0 THEN `forestPredict` ELSE NULL
	END
	) ELSE 0
	END AS gminf,
	CASE WHEN SUM(
		CASE WHEN `xgboostPredict` > 0 THEN 1 ELSE 0
	END
	) > 0 THEN MIN(
		CASE WHEN `xgboostPredict` > 0 THEN `xgboostPredict` ELSE NULL
	END
	) ELSE 0
	END AS gminx
	FROM
		`ai_predict_ontime`
	WHERE
		dataType = 'ai5d'
	GROUP BY stockDate, stockid
	) g
	ON
		a.stockid = g.stockid AND a.stockDate = g.stockDate
	WHERE
		a.dataType IN('ai', 'ai2d', 'ai4d', 'ai5d', 'aiGdn2') AND a.stockDate =(
		SELECT
			MAX(stockDate)
		FROM
			`ai_predict_ontime`
	)
	GROUP BY a.stockDate, a.stockid
	ORDER BY stockDate;
    """    
    # elif(datatype=='aiontime2'):
    #     command = f"""
	# select a.`stockid`, a.`stockDate`,  0 StockDiffRate,
    # cnt, maxx , maxf, maxx + maxf as maxPd, 
    # (x.TSEUP+ x.OTCUP)/(x.TSEDN+ x.OTCDN) dapan , 
    # c.StockDiffRate lastRate, priceRate(c.StockPrice, c.MA5) MA5
    # , priceRate(c.StockPrice, c.MA10) MA10, priceRate(c.StockPrice, c.MA20) MA20, priceRate(c.StockPrice, c.MASeason) MASeason, 
    # e.`maxPAR`,e.`maxAmt`, e.panVol5CntPos, e.panVol5CntNeg, e.panVol50CntPos, e.panVol50CntNeg
    # from ( SELECT stockDate, a.stockid, count(*) cnt, 
    #     max(xgboostPredict) maxx ,  max(forestPredict) maxf, max(xgboostPredict) + max(forestPredict) as maxPd
    #     FROM `ai_predict_ontime` a 
    # where dataType <> 'gdn' and dataType <> 'aigdn' and  a.stockDate = (SELECT MAX(stockDate) FROM `ai_predict_ontime`) 
    # group by `stockDate`, stockid having cnt >=3
    #     ) a 
    # INNER JOIN investBase b ON a.stockid = b.stockid AND a.stockDate = b.recDate 
    # INNER JOIN tradeData c ON a.stockid = c.stockid AND b.lastDate = c.transDate 

    # INNER JOIN alertList e ON a.stockid = e.stockid AND e.alertDate = a.stockDate  
    # Inner Join dapan x on x.dapanDate = a.stockDate 
    # """                           
    elif(datatype=='aiontime2'):
        command = f"""
	select a.`stockid`, a.`stockDate`,  priceRate(b.currPrice, b.lastPrice) StockDiffRate,
    cnt, maxx , maxf, maxx + maxf as maxPd, 
    (x.TSEUP+ x.OTCUP)/(x.TSEDN+ x.OTCDN) dapan , 
    c.StockDiffRate lastRate, priceRate(c.StockPrice, c.MA5) MA5
    , priceRate(c.StockPrice, c.MA10) MA10, priceRate(c.StockPrice, c.MA20) MA20, priceRate(c.StockPrice, c.MASeason) MASeason, 
    e.`maxPAR`,e.`maxAmt`, e.panVol5CntPos, e.panVol5CntNeg, e.panVol50CntPos, e.panVol50CntNeg
    from ( SELECT stockDate, a.stockid, count(*) cnt, 
        max(xgboostPredict) maxx ,  max(forestPredict) maxf, max(xgboostPredict) + max(forestPredict) as maxPd
        FROM `ai_predict_ontime` a 
    where dataType <> 'gdn' and dataType <> 'aigdn' and  a.stockDate = (SELECT MAX(stockDate) FROM `ai_predict_ontime`) 
    group by `stockDate`, stockid having cnt >=3
        ) a 
    INNER JOIN investBase b ON a.stockid = b.stockid AND a.stockDate = b.recDate 
    INNER JOIN tradeData c ON a.stockid = c.stockid AND b.lastDate = c.transDate 

    INNER JOIN alertList e ON a.stockid = e.stockid AND e.alertDate = a.stockDate  
    Inner Join dapan x on x.dapanDate = a.stockDate 
    """  
    return command     


# 從資料庫中讀取資料
def get_from_db_bool(command):
    conn = get_sql_connection()
    if conn is None:
        raise ConnectionError("Failed to connect to the database.")
    df = pd.read_sql(command, conn)
    return df

def get_from_db(command):
    df = pd.read_sql(command, engine)
    return df


# Function to prepare data for model prediction
def prepare_data(df, model, datatype='amt'):
    if(datatype=='end'):
        X_test = df.drop(['Log_ID', 'stockid', 'stockDate'], axis=1) 
    else:
        X_test = df.drop(['stockid', 'stockDate', 'StockDiffRate'], axis=1)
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
        # predictions = model.predict_proba(X_test)[:, 1] / float(threshold)
        predictions = model.predict_proba(X_test)[:, 1]
        return predictions
    except Exception as e:
        print(f"Error making predictions: {e}")
        return None


# Function to insert predictions into the database
# def insert_update_predictions(engine, df, predictions, model_name, dataType, dbDataType=None):
#     if dbDataType is None:
#         dbDataType = dataType
#     with engine.connect() as connection:
#         for index, row in df.iterrows():
#             stock_date = row['stockDate']
#             stock_id = row['stockid']
#             try:
#                 predict_value = predictions[index]
#             except IndexError:
#                 print(f"Index {index} out of bounds for predictions array.")
#                 continue

#             if predict_value >= 0.5:
#                 sql = f"""
#                 INSERT INTO `ai_predict` (`stockDate`, `StockID`, `{model_name}Predict`, `dataType`)
#                 VALUES (:stock_date, :stock_id, :predict_value, :dataType)
#                 ON DUPLICATE KEY UPDATE `{model_name}Predict` = VALUES(`{model_name}Predict`), `dataType` = VALUES(`dataType`);
#                 """
#                 try:
#                     connection.execute(text(sql), {
#                         'stock_date': stock_date,
#                         'stock_id': stock_id,
#                         'predict_value': predict_value, 
#                         'dataType': dbDataType
#                     })
#                 except Exception as e:
#                     print(f"Error executing SQL for stock_id {stock_id} on {stock_date}: {e}")

def insert_update_predictions(engine, df, predictions, groupKey, model_name, dataType, dbDataType=None):
    if dbDataType is None:
        dbDataType = dataType
    record_count = 0
    ontimerate = 0
    with engine.connect() as connection:
        for index, row in df.iterrows():
            Log_ID = row['Log_ID']
            try:    
                predict_value = predictions[index]
            except IndexError:
                print(f"Index {index} out of bounds for predictions array.")
                continue

            if predict_value >= 0.8:
                sql = f"""
                update `alertlog` 
                set `{model_name}` = :predict_value
                where `Log_ID` = :Log_ID ;
                """
                try:
                    connection.execute(text(sql), {
                        'Log_ID':  	Log_ID,
                        'predict_value': predict_value
                    })
                    record_count += 1
                except Exception as e:
                    print(f"Error executing SQL for stock_id {stock_id} on {stock_date}: {e}")
        if record_count > 0:
            print(f"{model_name}/{dataType}  Total records inserted/updated: {record_count}")

# Main function to predict once based on parameters
def predict_once(groupKey, model_name, loading_path, datatype, online=0, trainType='a', dbDataType=None, dataDate=None):
    #forest_threshold, xg_threshold = fetch_thresholds(engine, datatype)
    srcDataType = datatype

    if(dbDataType=='myGdn'):
        datatype = 'gdn'
    else:
        datatype = datatype

    if(trainType is None):
        ex_dataType = datatype
    else:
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
    if(datatype== 'ai' or datatype == 'ai2d' or datatype == 'ai3d' or datatype == 'ai4d'):
        query = fetch_ai_sql(groupKey, online, datatype)
    elif(datatype == 'aiGdn' or datatype == 'aiGdn2'):
        query = fetch_aigdn_sql(groupKey, online, datatype)
    elif(datatype == 'ai5d' ):
        query = fetch_ai5d_sql(groupKey, online, datatype)       
    elif(datatype == 'ai6d' ):
        query = fetch_ai5d_sql(groupKey, online, datatype)      
    elif(datatype == 'aiontime' ):
        query = fetch_ai5d_sql(groupKey, online, datatype)  
    elif(datatype == 'aiontime2' ):
        query = fetch_ai5d_sql(groupKey, online, datatype)   
    elif(datatype == 'end' ):
        query = fetch_end_sql(groupKey, dataDate, datatype)                            
    else:
        query = fetch_sql(groupKey, online, datatype, trainType)

    #中文問題
    if(datatype == 'bool'  or datatype == 'aiGdn' or datatype == 'aiGdn2'): 
        df = get_from_db_bool(query)
    else:
        df = get_from_db(query)

    if df.empty:
        print(f"{ex_dataType}:No data fetched from the database. ")
        return
    
    # if(datatype == 'ai'):
    #     if(online == 0 and datatype == 'ai'):
    #         sqlStr = f"truncate table `ai_predict` "
    #     elif(online == 1 and datatype == 'ai'):
    #         sqlStr = f"delete from `ai_predict` where `dataType` = '{datatype}' and `stockDate` = CURRENT_DATE "
    #     execute_sql_command(sqlStr)
        
    X_test = prepare_data(df, model, datatype)
    if X_test.empty:
        print(f"No valid data for prediction using model '{model_name}'.")
        return

    predictions = make_predictions(model, X_test, thresholds[model_name])
    # 檢查預測結果是否為 None
    if predictions is None:
        print("Predictions could not be made due to an error.")
    else:
        insert_update_predictions(engine, df, predictions, groupKey, model_name, srcDataType, dbDataType)


def adjstTablesOnline(groupKey):
    sqlStr = f"update `ai_params` set `forestScore` = calc_confusion_matrix_str(`forestMatrix`), `xgScore` = calc_confusion_matrix_str(`xgMatrix`) where `newParsed`= 1"
    execute_sql_command(sqlStr)

    sqlStr = f"update `ai_predict_ontime` a inner join ai_params b on a.`dataType`=b.`dataType` and b.newParsed=1 set a.fscore = b.forestScore, a.xgscore = b.xgScore where groupKey = '{groupKey}'"
    execute_sql_command(sqlStr)

# Main function to execute the script
def main(groupKey, datatype, loading_path, startdate, enddate, online=0, trainType = None, dbDataType=None):
    if(trainType is None):
        ex_dataType = datatype
    else:
        ex_dataType = datatype + '_' + trainType 
    model_name = f'forest'
    predict_once(groupKey, model_name, loading_path, datatype, online, trainType, dbDataType, startdate)
    #model_name = f'xgboost_model'
    model_name = f'xgboost'
    predict_once(groupKey, model_name, loading_path, datatype, online, trainType, dbDataType, startdate)
    
    # if len(sys.argv) >= 5:
    #     #end this program
    #     sys.exit()
    print (f"{ex_dataType}: {model_name} Prediction completed.")



# deviation or amt
if __name__ == "__main__":
    #groupKey is yyyyMMddHHmmss
    groupKey = datetime.now().strftime('%Y%m%d%H%M%S')
    current_date = datetime.now().strftime('%Y-%m-%d')

    # sqlStr = """INSERT INTO `dapan`(`dapanDate`, `TSEUP`, `TSEDN`, `TSETOP`, `TSEBTM`, 
    # `OTCUP`, `OTCDN`, `OTCTOP`, `OTCBTM`, `XINUP`, `XINDN`) 
    # SELECT recDate, sum(if(stocktype = '上市' AND onTimePrice > lastPrice, 1, 0)) TESUP, 
    # sum(if(stocktype = '上市' AND onTimePrice < lastPrice, 1, 0)) TESDN, 
    # sum(if(stocktype = '上市' AND PriceRate(onTimePrice, lastPrice) > 8, 1, 0)) TSETOP, 
    # sum(if(stocktype = '上市' AND PriceRate(onTimePrice, lastPrice) < -8, 1, 0)) TSEBTM, 
    # sum(if(stocktype = '上櫃' AND onTimePrice > lastPrice, 1, 0)) OTCUP, 
    # sum(if(stocktype = '上櫃' AND onTimePrice < lastPrice, 1, 0)) OTCDN, 
    # sum(if(stocktype = '上櫃' AND PriceRate(onTimePrice, lastPrice) > 8, 1, 0)) OTCTOP, 
    # sum(if(stocktype = '上櫃' AND PriceRate(onTimePrice, lastPrice) < -8, 1, 0)) OTCBTM, 
    # sum(if(stocktype = '興櫃' AND onTimePrice > lastPrice, 1, 0)) XINUP, 
    # sum(if(stocktype = '興櫃' AND onTimePrice < lastPrice, 1, 0)) XINDN 
    # FROM investbase 
    # ON DUPLICATE KEY UPDATE `TSEUP` = VALUES(`TSEUP`), `TSEDN` = VALUES(`TSEDN`), 
    # `TSETOP` = VALUES(`TSETOP`),`TSEBTM` = VALUES(`TSEBTM`),`OTCUP` = VALUES(`OTCUP`),
    # `OTCDN` = VALUES(`OTCDN`),`OTCTOP` = VALUES(`OTCTOP`),`OTCBTM` = VALUES(`OTCBTM`),
    # `XINUP` = VALUES(`XINUP`),`XINDN` = VALUES(`XINDN`)"""
    # execute_sql_command(sqlStr)    
    # current_date = datetime.now().strftime('%Y-%m-%d')
    
    ###########################################
    # main(groupKey, 'end', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'd')
    # main(groupKey, 'ivst', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'd')     
    # main(groupKey, 'quan', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'd') 
    

    # main(groupKey, 'amt', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'a')
    # main(groupKey, 'amt', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'b')
    # main(groupKey, 'amt', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'c')
    
    # main(groupKey, 'zhu', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'a')
    # main(groupKey, 'zhu', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'b')
    # main(groupKey, 'zhu', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'c')

    # main(groupKey, 'pavr', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'a')  
    # main(groupKey, 'pavr', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'b')  
    # main(groupKey, 'pavr', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'c')  

    # main(groupKey, 'gdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'a')
    # main(groupKey, 'gdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'b')
    # main(groupKey, 'gdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'c')

    # main(groupKey, 'xin', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'a') 
    # main(groupKey, 'xin', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'b')
    # main(groupKey, 'xin', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'c')  

    # main(groupKey, 'bool', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1, 'd')

    # main(groupKey, 'ai', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1)        
    # main(groupKey, 'ai2d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1) 
    # main(groupKey, 'ai3d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1) 
    # main(groupKey, 'ai4d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1) 
    # main(groupKey, 'aiGdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1)    
    # main(groupKey, 'aiGdn2', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1)    
    # main(groupKey, 'ai5d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1) 
    # main(groupKey, 'ai6d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1)
    # main(groupKey, 'aiontime', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1)
    # main(groupKey, 'aiontime2', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 1)    
    # adjstTablesOnline(groupKey)
    
    ###########################################

    #main(groupKey, 'end', 'F:\scott_home\MyStock\pythonTool', '2024-11-13', current_date, 1, 'd')
    # Loop through each alertDate from the alertlog table
    alert_dates_query = "SELECT DISTINCT alertDate FROM `alertlog` ORDER BY alertDate"
    alert_dates = get_from_db(alert_dates_query)['alertDate'].tolist()
    for alert_date in alert_dates:
        main(groupKey, 'end', 'D:\scott_home\MyStock\pythonTool', alert_date, current_date, 1, 'd')
    ####################################################
    # for alert_date in alert_dates:
    #     main(groupKey, 'end', 'F:\\scott_home\\MyStock\\pythonTool', alert_date, current_date, 1, 'd')
 