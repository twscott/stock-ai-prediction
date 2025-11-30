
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
groupKey = datetime.now().strftime('%Y%m%d%H%M%S')
current_date = datetime.now().strftime('%Y-%m-%d')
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

# def fetch_end_sql(groupKey, stockdate, datatype='end', trainType='d'):
#     command = f"""
# 		SELECT a.stockid, a.transDate stockDate, 
#          a.StockDiffRate StockDiffRate, 
# 		a.messRise + a.instantRise messINst_a , 
#         a.messRise mess_a, a.instantRise instance_a, 
		
# 		y.messRise + y.instantRise messINst_y,  
# 		y.messRise mess_y, y.instantRise instance_y, 
		
#         priceRate(a.OpenPriec, a.lastPrice) a_open, priceRate(y.OpenPriec, y.lastPrice) y_open, priceRate(y.HPrice, y.lastPrice) y_HR, priceRate(y.LPrice, y.lastPrice) y_LR, 
		
#         priceRate(y.StockPrice,y.MA5 ) MA5, priceRate(y.StockPrice,y.MA10 ) MA10, priceRate(y.StockPrice,y.MA20 ) MA20,
# 		y.lastVolRate ylvolrate ,y.avg5VolRate y5volrate, 
		
		
		
# 		b.maxAmt + ifnull(c.maxAmt,0) amt , b.maxPAR + ifnull(c.maxPar,0) MPar, 
		
# 		b.panVol5CntPos+ 3* b.panVol50CntPos zhu, 		
# 		b.maxAmt bmaxAmt , b.maxPAR bMaxOar, 
		
# 		ifnull(c.panVol5CntPos,0) + 3* ifnull(c.panVol50CntPos,0) c_zhu, 
		
# 		c.maxAmt cmaxAmt , 
# 		c.maxPAR cMaxOar, 
		
#         ifnull(c.panVol5CntPos,0) + 3* ifnull(c.panVol50CntPos,0) + b.panVol5CntPos+ 3* b.panVol50CntPos allZhu		 

# 		FROM `tradedata` a 
# 		inner join alertList b on a.stockid = b.stockid and a.transDate = b.alertDate 
# 		left join alertList c on a.stockid = c.stockid and a.lastDate = c.alertDate 
# 		inner join tradedata x on x.lastDate = a.TransDate and x.StockID=a.stockid 
# 		inner join tradedata y on a.lastDate = y.TransDate and y.StockID=a.stockid and y.StockDiffRate < 2
# 		where a.StockDiffRate < 2 and a.transDate ='{stockdate}'
#         """
#     return command  


def fetch_sql(groupKey, online=0, datatype='amt', trainType='a', stockdate='2021-06-01'):
    command = """
    SELECT b.stockid, a.alertDate AS stockDate, 
        a.`maxPAR` maxPAR, a.`maxAmt` maxAmt, a.posAmtCnt - a.negAmtCnt amtDiff, 		
        a.paRatePosCnt - a.paRateNegCnt zhuDiff,
        (a.`panVol50CntPos` * 3 + a.`panVol5CntPos` - a.`panVol50CntNeg` * 3 - a.`panVol5CntNeg`) S0zhujin,
		
        priceRate(b.CurrPrice, b.lastPrice) as StockDiffRate,  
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
        command += """ , jumpKong(b.OpenPriec, b.CurrPrice, g.OpenPriec, g.StockPrice) AS bjumpKong """

    command += """    
        , g.jumpKong AS gjumpKong, h.jumpKong AS hjumpKong, 
        CASE g.StockType 
            WHEN '上市' THEN (TSEUP / (TSEUP + TSEDN)) 
            WHEN '上櫃' THEN (OTCUP / (OTCUP + OTCDN)) 
            WHEN '興櫃' THEN (XINUP / (XINUP + XINDN)) 
            ELSE 0.5 
        END AS dapanrate
    """

    command += f"""
    FROM alertlist a 
    INNER JOIN alertLog b ON a.stockid = b.stockid AND a.alertDate = b.alertDate and b.groupKey = '{groupKey}'  
    INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate 
    INNER JOIN tradeData h ON h.stockid = a.stockid AND h.TransDate = g.lastDate
    INNER JOIN dapan x ON x.dapanDate = b.alertDate
    """

    # Add conditions for 'trainType'
    if trainType == 'a': 
        command += """ AND (TSEUP + OTCUP) / (TSEDN + OTCDN) >= 1.2 """
    elif trainType == 'b':
        command += """ AND (TSEUP + OTCUP) / (TSEDN + OTCDN) >= 0.8 AND (TSEUP + OTCUP) / (TSEDN + OTCDN) < 1.2 """
    elif trainType == 'c':
        command += """ AND (TSEUP + OTCUP) / (TSEDN + OTCDN) < 0.8 """
    if datatype == 'ych': #昨天被選中
         command += f"""  INNER JOIN
         (SELECT distinct a.stockid, a.stockDate FROM `ai_predict` a 
         where a.`dataType` in ('aiL5', 'ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'ai5d', 'ai6d', 'aiontime', 'aiontime2', 'aiontimeYch')  
         and (xgboostPredict >= 0.75 or forestPredict >= 0.75 or (xgboostPredict+forestPredict) > 1.35 ) 
         and stockDate >= DATE_SUB('{stockdate}', INTERVAL 4 DAY) ) q
          on q.stockid = a.stockid and q.stockDate = b.lastDate """
    # Add conditions based on 'datatype'
    if datatype == 'apz':
        command += """  where
            (a.maxAmt >= 3 or maxPAR > 30 or a.`panVol50CntPos` * 3 + a.`panVol5CntPos` >=5 ) and
            (a.posAmtCnt  - a.negAmtCnt >= 0) and PriceRate(g.StockPrice, g.MA5) <= 6 and
            (a.pApRatePosCnt - pApRateNegCnt) >= 0
        """
    elif (datatype == 'RFR'):
        command = command + """  where 
            (b.messRise + b.instantMass + b.instantRise + 1)/(b.messFall + b.instantFall) >= 2  and (a.posAmtCnt  - a.negAmtCnt >= 1) 
            and PriceRate(g.StockPrice, g.MA5) <= 6 and (a.pApRatePosCnt - pApRateNegCnt) >= 1  
         """           
    elif(datatype == 'amt'):
        command = command + """  where
            (a.maxAmt >= 3.5 ) and ( a.maxPAR >= 5) and (a.posAmtCnt  - a.negAmtCnt >= 1)
            and PriceRate(g.StockPrice, g.MA5) <= 6 and (a.pApRatePosCnt - pApRateNegCnt) >= 1
            and (g.stockDiffRate <= 2 )
            and g.stocktype <> '興櫃'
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
         and g.stocktype <> '興櫃'
         """
    elif (datatype == 'quan'):
          command = command + """ where
         (g.quanziRate > 12 or h.quanziRate >= 12 )  and (a.maxamt >= 5 or a.maxPAR >= 40)
         and (a.posAmtCnt - a.negAmtCnt) >= 1 and g.stockDiffRate <= 2
         and g.stocktype <> '興櫃' """
    elif (datatype == 'xin'):
          command = command + """ where
         (a.maxAmt >= 3  or  a.maxPAR >= 40) and g.stocktype = '興櫃'
         and a.posAmtCnt - a.negAmtCnt >= 1
         and g.stockDiffRate <= 2.5  """
    elif (datatype == 'zhu'):
          command = command + """ where
         PriceRate(g.StockPrice, g.MA5) <= 6  and a.maxAmt >= 3
         and a.posAmtCnt - a.negAmtCnt >= 2
         and g.stockDiffRate <= 3 and g.stocktype <> '興櫃'
         having S0zhujin >= 3  """
    elif(datatype=='gdn'):
        command += """ where
            (PriceRate(b.CurrPrice, b.lastPrice) + g.stockDiffRate >= 5
            OR PriceRate(b.CurrPrice, b.lastPrice) > 4)
            and b.panVol5CntNeg >= 1
          having ( guai5 >= 3 or guai10 >= 3 )
        """
    return command


# ai or ai2d
def fetch_ai_sql(groupKey, online=0, datatype='ai'):
    command = f"""
            SELECT a.stockid, a.alertDate stockDate, priceRate(a.CurrPrice, a.lastPrice) StockDiffRate,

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
            
            IFNULL(i.`forestPredict`, 0) AS quan_forest, 
            IFNULL(i.`xgboostPredict`, 0) AS quan_xg, 
            IFNULL(i.`forestPredict`, 0) * IFNULL(i.`fscore`, 0) + IFNULL(i.`xgboostPredict`, 0) +  IFNULL(i.`xgscore`, 0) AS quan_score, 

            IFNULL(h.forestPredict, 0) AS apz_forest,
            IFNULL(h.xgboostPredict, 0) AS apz_xg,
            IFNULL(h.fscore, 0) * IFNULL(h.forestPredict, 0) + IFNULL(h.xgscore, 0) * IFNULL(h.xgboostPredict, 0) AS apz_score,        
    
            IFNULL(m.`forestPredict`, 0) AS rfr_forest, 
            IFNULL(m.`xgboostPredict`, 0) AS rfr_xg,
            IFNULL(m.`fscore`, 0) * IFNULL(m.`forestPredict`, 0) + IFNULL(m.`xgscore`, 0) * IFNULL(m.`xgboostPredict`, 0) AS rfr_score,
            
            IFNULL(k.forestPredict, 0) AS ych_forest,
            IFNULL(k.xgboostPredict, 0) AS ych_xg,
            IFNULL(k.fscore, 0) * IFNULL(k.forestPredict, 0) + IFNULL(k.xgscore, 0) * IFNULL(k.xgboostPredict, 0) AS ych_score,        
    
            g.maxAmt AS maxAmt,
        g.posAmtCnt - g.negAmtCnt AS amtDiff,
        g.paRatePosCnt - g.paRateNegCnt AS zhuDiff,
        (g.panVol50CntPos * 3 + g.panVol5CntPos - g.panVol50CntNeg * 3 - g.panVol5CntNeg) AS S0zhujin,
        (OTCUP+TSEUP) /(OTCDN+TSEDN) AS dapanrate  

        FROM alertLog a 
        Inner JOIN ai_predict_ontime p ON  p.groupKey = '{groupKey}' 
        AND p.StockID = a.StockID AND p.dataType in ('amt', 'pavr', 'zhu', 'bool', 'ivst', 'quan', 'ych') 
        LEFT JOIN ai_predict_ontime b ON  b.groupKey = '{groupKey}'
         AND b.StockID = a.StockID AND b.dataType = 'amt' 
    """
    
    if datatype == 'ai2d':
        command += "AND b.xgboostPredict > 0.6 "
    
    command += f"""
        LEFT JOIN ai_predict_ontime c ON  c.groupKey = '{groupKey}' 
        AND c.StockID = a.StockID AND c.dataType = 'pavr'
    """
    
    if datatype == 'ai2d':
        command += "AND c.xgboostPredict > 0.6 "
    
    command += f"""
        LEFT JOIN ai_predict_ontime d ON  d.groupKey = '{groupKey}' 
        AND d.StockID = a.StockID AND d.dataType = 'zhu'
    """
    
    if datatype == 'ai2d':
        command += "AND d.xgboostPredict > 0.6 "
    
    command += f"""
        LEFT JOIN ai_predict_ontime e ON  e.groupKey = '{groupKey}' 
         AND e.StockID = a.StockID AND e.dataType = 'bool'
    """
    
    if datatype == 'ai2d':
        command += "AND e.xgboostPredict > 0.6 "
    
    command += f"""
        LEFT JOIN ai_predict_ontime f ON  f.groupKey = '{groupKey}' 
        AND f.StockID = a.StockID AND f.dataType = 'ivst'
    """
    
    if datatype == 'ai2d':
        command += "AND f.xgboostPredict > 0.6 "
    
    command += f"""
        LEFT JOIN ai_predict_ontime i ON  i.groupKey = '{groupKey}' 
        AND i.StockID = a.StockID AND i.dataType = 'quan'
    """
    
    if datatype == 'ai2d':
        command += "AND i.xgboostPredict > 0.6 "

    command += f"""
        LEFT JOIN ai_predict_ontime h ON  h.groupKey = '{groupKey}' 
        AND h.StockID = a.StockID AND h.dataType = 'apz'
    """
    if datatype == 'ai2d':
        command += "AND h.xgboostPredict > 0.6 "
        
    command += f"""
        LEFT JOIN ai_predict_ontime m ON  m.groupKey = '{groupKey}'
        AND m.StockID = a.StockID AND m.dataType = 'RFR'
    """  
    if datatype == 'ai2d':
        command += "AND m.xgboostPredict > 0.6 "
                
    if datatype == 'aiYch':
        command += """
            Inner JOIN ai_predict_ontime k ON a.lastDate = k.stockDate AND k.StockID = a.StockID AND k.dataType = 'ych'
        """
        if datatype == 'ai2d':
            command += "AND m.xgboostPredict > 0.6 "
    else:
        command += """
            LEFT JOIN ai_predict_ontime k ON a.lastDate = k.stockDate AND k.StockID = a.StockID AND k.dataType = 'ych'
        """
        if datatype == 'ai2d':
            command += "AND k.xgboostPredict + k.forestPredict > 0.6 "

    command += """
        Left JOIN alertList g ON g.alertDate = a.alertDate AND g.StockID = a.StockID 
    """
    # if datatype in ['aiGdn', 'aiGdn2']:
    if datatype == 'aiGdn' or datatype == 'aiGdn2'  or datatype == 'aiL5' or datatype == 'aiYch':
        command += f"""
        LEFT JOIN ai_predict_ontime j ON  b.groupKey = '{groupKey}' 
        AND j.StockID = a.StockID  AND j.dataType = 'gdn' 
        """
    # else:
    #     command += "Inner JOIN alertList g ON g.alertDate = a.lastDate AND g.StockID = a.StockID "
    
    command += """
        INNER JOIN dapan x ON x.dapanDate = a.alertDate
    """

    if datatype == 'aiGdn' or datatype == 'aiGdn2' or datatype == 'aiL5' or datatype == 'aiYch':
        command += f"""
        WHERE 
        a.groupKey = '{groupKey}'  and 
        (IFNULL(b.forestPredict, 0) + IFNULL(b.xgboostPredict, 0) +
        IFNULL(c.forestPredict, 0) + IFNULL(c.xgboostPredict, 0) +  
        IFNULL(d.forestPredict, 0) + IFNULL(d.xgboostPredict, 0) +
        IFNULL(e.forestPredict, 0) + IFNULL(e.xgboostPredict, 0) + 
        IFNULL(f.forestPredict, 0) + IFNULL(f.xgboostPredict, 0) +
        IFNULL(i.forestPredict, 0) + IFNULL(i.xgboostPredict, 0) + 
        IFNULL(h.forestPredict, 0) + IFNULL(h.xgboostPredict, 0) + 
        IFNULL(k.forestPredict, 0) + IFNULL(k.xgboostPredict, 0)) > 0  
        """
    elif datatype != 'ai3d':
        command += f"""
        WHERE
        a.groupKey = '{groupKey}'  and 
        (IFNULL(b.forestPredict, 0) + IFNULL(b.xgboostPredict, 0) + IFNULL(d.forestPredict, 0) + IFNULL(d.xgboostPredict, 0) +
        IFNULL(e.forestPredict, 0) + IFNULL(e.xgboostPredict, 0) + IFNULL(f.forestPredict, 0) + IFNULL(f.xgboostPredict, 0) +
        IFNULL(c.forestPredict, 0) + IFNULL(c.xgboostPredict, 0) + IFNULL(i.forestPredict, 0) + IFNULL(i.xgboostPredict, 0)
        + IFNULL(h.forestPredict, 0) + IFNULL(h.xgboostPredict, 0) 
        + IFNULL(k.forestPredict, 0) + IFNULL(k.xgboostPredict, 0)) > 0  
        """
    else:
        command += f"""
        WHERE
        a.groupKey = '{groupKey}'  and 
        ((b.dataType = 'amt' AND (b.xgboostPredict + b.forestPredict) >= 0.8) OR 
        (c.dataType = 'pavr' AND (c.xgboostPredict + c.forestPredict) >= 0.8) OR
        (d.dataType = 'zhu' AND d.xgboostPredict + d.forestPredict >= 0.8) OR
        (e.dataType = 'bool' AND e.xgboostPredict + e.forestPredict>= 0.8) OR
        (f.dataType = 'ivst' AND f.xgboostPredict + f.forestPredict >= 0.8) OR
        (h.dataType = 'apz' AND h.xgboostPredict + h.forestPredict >= 0.8) OR 
        (m.dataType = 'RFR' AND m.xgboostPredict + m.forestPredict >= 0.8) OR            
        (k.dataType = 'ych' AND k.xgboostPredict + k.forestPredict >= 0.8) OR    
        (i.dataType = 'quan' AND i.xgboostPredict + i.forestPredict >= 0.8) )
        """
    if datatype == 'ai4d':  #今天已經漲超過4%
        command += """ AND priceRate(a.CurrPrice, a.lastPrice) >= 4 """
    elif datatype == 'aiL5': 
        command += """ AND priceRate(a.CurrPrice, a.lastPrice) <= 5 """        
    return command

def fetch_aigdn_sql(groupKey, online=0, datatype='aiGdn'):   
    command = f"""
        SELECT a.stockid,  a.StockDate stockDate, priceRate(z.CurrPrice, 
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

        IFNULL(h.forestPredict, 0) AS apz_forest,
        IFNULL(h.xgboostPredict, 0) AS apz_xg,
        IFNULL(h.fscore, 0) * IFNULL(h.forestPredict, 0) + IFNULL(h.xgscore, 0) * IFNULL(h.xgboostPredict, 0) AS apz_score,        

        IFNULL(m.`forestPredict`, 0) AS rfr_forest, 
        IFNULL(m.`xgboostPredict`, 0) AS rfr_xg,
        IFNULL(m.`fscore`, 0) * IFNULL(m.`forestPredict`, 0) + IFNULL(m.`xgscore`, 0) * IFNULL(m.`xgboostPredict`, 0) AS rfr_score,
		
        IFNULL(k.forestPredict, 0) AS ych_forest, 
        IFNULL(k.xgboostPredict, 0) AS ych_xg,
        IFNULL(k.fscore, 0) * IFNULL(k.forestPredict, 0) + IFNULL(k.xgscore, 0) * IFNULL(k.xgboostPredict, 0) AS ych_score,

        IFNULL(j.`forestPredict`, 0) AS gdn_forest, IFNULL(j.`xgboostPredict`, 0) AS gdn_xg, 
        IFNULL(j.`forestPredict`, 0) * IFNULL(j.`fscore`, 0) * IFNULL(j.`xgboostPredict`, 0) +  IFNULL(j.`xgscore`, 0) AS gdn_score  		
  
        , g.`maxAmt` maxAmt
        , g.posAmtCnt - g.negAmtCnt amtDiff
        , g.paRatePosCnt - g.paRateNegCnt zhuDiff
        ,(g.`panVol50CntPos` * 3 + g.`panVol5CntPos` - g.`panVol50CntNeg` * 3 - g.`panVol5CntNeg`) S0zhujin,        
        (OTCUP+TSEUP)/(OTCDN+TSEDN) dapanrate 

        
        # a 明天(預測日)， 其他:今天 b:amt, c:pavr, d:zhu, e:bool, f:ivst, i:quan, j:gdn 
        FROM ai_predict_ontime a 
        inner join alertLog z on a.stockId = z.stockid and a.stockDate=z.alertDate and z.groupKey = '{groupKey}'
        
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
        
        LEFT JOIN ai_predict h ON a.stockDate = h.stockDate AND h.StockID = a.StockID 
        AND h.dataType = 'apz' 
        
        LEFT JOIN `ai_predict_ontime` m ON a.stockDate = h.stockDate AND m.`StockID` = a.StockID
        AND m.dataType = 'RFR' and m.groupKey = '{groupKey}'
        
    """
    if datatype == 'ai2d':
        command += "AND h.xgboostPredict + h.forestPredict > 0.6 "

    if datatype == 'aiYch':
        command += """
        INNER JOIN ai_predict k ON a.stockDate = k.stockDate AND k.StockID = a.StockID AND k.dataType = 'ych'
        """
    else:
        command += """
        LEFT JOIN ai_predict k ON a.stockDate = k.stockDate AND k.StockID = a.StockID AND k.dataType = 'ych'
        """
        if datatype == 'ai2d':
            command += "AND k.xgboostPredict + k.forestPredict > 0.6 "

    command += f"""
        LEFT JOIN `ai_predict_ontime` j ON a.stockDate = j.stockDate AND j.`StockID` = a.StockID 
        AND j.dataType = 'gdn' and j.groupKey =  '{groupKey}'
        # and i.xgboostPredict > 20 
               
        left join `alertList` g on g.alertDate = a.stockDate and g.`StockID` = a.StockID
        inner join dapan x on x.dapanDate = a.stockDate 
        where a.dataType in ('gdn' , 'amt', 'pavr', 'zhu', 'bool', 'ivst', 'quan', 'ych') 
        and a.groupKey = '{groupKey}' 
        order by a.`stockDate`
        """
    return command     


def fetch_ai5d_sql(groupKey, online=0, datatype='ai5d'):
    command = ""
    if datatype == 'ai5d':
        command = f"""
        SELECT a.stockid,  a.StockDate stockDate, 0 StockDiffRate, 
        IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
        IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
        IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
        IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
        IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
        
        IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
        IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
        
            priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
            priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
            if(h.EPS is null, 0,1 ) , h.turnoverRate 
        
        FROM `ai_predict_ontime` a 
        LEFT JOIN ai_predict_ontime c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' 
        LEFT JOIN ai_predict_ontime d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' 
        LEFT JOIN ai_predict_ontime e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' 
        LEFT JOIN ai_predict_ontime f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' 
        LEFT JOIN ai_predict_ontime f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' 
        
        LEFT JOIN ai_predict_ontime g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' 
        LEFT JOIN ai_predict_ontime k ON a.`AI_ID`=k.`AI_ID` AND g.dataType = 'ych' 
        
        INNER JOIN tradeData b ON a.stockid = b.stockid AND a.stockDate = b.transDate 
        Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.lastDate  
        WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiL5', 'aiGdn2', 'ych')   
        and a.groupKey = '{groupKey}'
        ORDER BY a.stockDate, a.stockid     
        """
    elif datatype == 'ai6d':
        command = f"""
        SELECT a.stockid,  a.StockDate stockDate, 0 StockDiffRate,
        IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
        IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
        IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
        IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
        IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
        
        IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
        IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
        
                priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
                priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
                if(h.EPS is null, 0,1 ) , h.turnoverRate , h.stockDiffRate d0 , 
                (i.vol/i.Mv5) mv5R,  (i.vol/i.Mv14) mv14R,  (i.vol/i.Mv35) mv35R 
                           
        FROM `ai_predict_ontime` a 
        LEFT JOIN ai_predict_ontime c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict >= 0.75
        LEFT JOIN ai_predict_ontime d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict >= 0.75
        LEFT JOIN ai_predict_ontime e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict >= 0.75
        LEFT JOIN ai_predict_ontime f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict >= 0.75
        LEFT JOIN ai_predict_ontime f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' and f1.xgboostPredict >= 0.75
        
        LEFT JOIN ai_predict_ontime g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict >= 0.75
        LEFT JOIN ai_predict_ontime k ON a.`AI_ID`=k.`AI_ID` AND g.dataType = 'ych' and k.xgboostPredict >= 0.75 
        
        INNER JOIN tradeData b ON a.stockid = b.stockid AND a.stockDate = b.transDate 
        Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.lastDate 
        inner join stock60days i on i.stockid = a.stockid and i.stockDate = b.lastDate 
        
        WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiL5', 'aiGdn2', 'ych') 
        and a.groupKey = '{groupKey}'
        ORDER BY a.stockDate, a.stockid          
            """  
    elif(datatype=='aiontime'):
        command = f"""
        SELECT a.stockid,  a.StockDate stockDate, 0 StockDiffRate,
        IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
        IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
        IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
        IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
        IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
        
        IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
        IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
        
                priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
                priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
                if(h.EPS is null, 0,1 ) , h.turnoverRate , h.stockDiffRate d0 , 
                (i.vol/i.Mv5) mv5R,  (i.vol/i.Mv14) mv14R,  (i.vol/i.Mv35) mv35R 
                
        FROM `ai_predict_ontime` a 
        LEFT JOIN ai_predict_ontime c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict + c.forestPredict >= 1.2
        LEFT JOIN ai_predict_ontime d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict + d.forestPredict >= 1.2
        LEFT JOIN ai_predict_ontime e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict + e.forestPredict >= 1.2
        LEFT JOIN ai_predict_ontime f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict + f.forestPredict >= 1.2
        LEFT JOIN ai_predict_ontime f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' and f1.xgboostPredict + f1.forestPredict >= 1.2
        
        LEFT JOIN ai_predict_ontime g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict + g.forestPredict >= 1.2
        LEFT JOIN ai_predict_ontime k ON a.`AI_ID`=k.`AI_ID` AND g.dataType = 'ych' and k.xgboostPredict + k.forestPredict >= 1.2
        
        INNER JOIN tradeData b ON a.stockid = b.stockid AND a.stockDate = b.transDate 
        Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.lastDate 
        inner join stock60days i on i.stockid = a.stockid and i.stockDate = b.lastDate 
        
        WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiL5', 'aiGdn2', 'ych')  
        and a.groupKey = '{groupKey}'
        ORDER BY a.stockDate, a.stockid      
    """    
    elif(datatype=='aiontime2'):
        command = f"""
	    SELECT a.stockid,  a.StockDate stockDate, 0 StockDiffRate,  
        IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
                IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
                IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
                IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
                IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
                
                IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
                IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
                
                priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
                priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
                if(h.EPS is null, 0,1 ) , h.turnoverRate , h.stockDiffRate d0 , 
                (i.vol/i.Mv5) mv5R,  (i.vol/i.Mv14) mv14R,  (i.vol/i.Mv35) mv35R 
                
                FROM `ai_predict_ontime` a 
                LEFT JOIN ai_predict_ontime c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict + c.forestPredict >= 1
                LEFT JOIN ai_predict_ontime d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict + d.forestPredict >= 1
                LEFT JOIN ai_predict_ontime e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict + e.forestPredict >= 1
                LEFT JOIN ai_predict_ontime f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict + f.forestPredict >= 1
                LEFT JOIN ai_predict_ontime f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' and f1.xgboostPredict + f1.forestPredict >= 1
                
                LEFT JOIN ai_predict_ontime g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict + g.forestPredict >= 1 
                Inner JOIN ai_predict_ontime k ON a.`AI_ID`=k.`AI_ID` AND k.dataType = 'ych' 

                INNER JOIN tradeData b ON a.stockid = b.stockid AND a.stockDate = b.transDate 
                Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.lastDate 
                inner join stock60days i on i.stockid = a.stockid and i.stockDate = b.lastDate                 
                
                WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'aiGdn', 'ych') 
        and a.groupKey = '{groupKey}'
        ORDER BY a.stockDate, a.stockid    
    """       
    elif(datatype=='aiontimeYch'): # 本日 正 dataType 種類 >= 3 種
        command = f"""
        	    SELECT a.stockid,  a.StockDate stockDate, 0 StockDiffRate,  
                IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
                IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
                IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
                IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
                IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
                
                IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
                IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
                
                priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
                priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
                if(h.EPS is null, 0,1 ) , h.turnoverRate , h.stockDiffRate d0 , 
                (i.vol/i.Mv5) mv5R,  (i.vol/i.Mv14) mv14R,  (i.vol/i.Mv35) mv35R 
                
                FROM `ai_predict_ontime` a 
                LEFT JOIN ai_predict_ontime c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict + c.forestPredict >= 1
                LEFT JOIN ai_predict_ontime d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict + d.forestPredict >= 1
                LEFT JOIN ai_predict_ontime e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict + e.forestPredict >= 1
                LEFT JOIN ai_predict_ontime f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict + f.forestPredict >= 1
                LEFT JOIN ai_predict_ontime f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' and f1.xgboostPredict + f1.forestPredict >= 1
                
                LEFT JOIN ai_predict_ontime g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict + g.forestPredict >= 1 
                Inner JOIN ai_predict_ontime k ON a.`AI_ID`=k.`AI_ID` AND k.dataType = 'ych' 
                
                INNER JOIN tradeData b ON a.stockid = b.stockid AND a.stockDate = b.transDate 
                Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.lastDate 
                inner join stock60days i on i.stockid = a.stockid and i.stockDate = b.lastDate                  
                
                WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'aiGdn', 'ych') 
                and a.groupKey = '{groupKey}'
                ORDER BY a.stockDate, a.stockid  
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
        X_test = df.drop(['stockid', 'stockDate'], axis=1) 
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
def make_predictions(model, X_test, threshold, datatype, groupKey):
    try:
        # predictions = model.predict_proba(X_test)[:, 1] / float(threshold)
        predictions = model.predict_proba(X_test)[:, 1]
        return predictions
    except Exception as e:
        print(f"!!!!!!!  Error making predictions for datatype '{datatype}' and groupKey '{groupKey}': {e}")
        import time
        time.sleep(60)  # Pause for 5 seconds
        return None


# Funct
def insert_update_predictions(engine, df, predictions, groupKey, model_name, dataType, dbDataType=None,stage=1, threshold=0.5):
    if dbDataType is None:
        dbDataType = dataType
    if(stage==0):
        predict_value_threshold = 1
    elif(threshold<0.5):
        predict_value_threshold = 0.5
    else:
        predict_value_threshold = threshold

    record_count = 0
    ontimerate = 0
    with engine.connect() as connection:
        for index, row in df.iterrows():
            stock_date = row['stockDate']
            stock_id = row['stockid']
            ontimerate = row['StockDiffRate']
            try:    
                predict_value = predictions[index]
            except IndexError:
                print(f"Index {index} out of bounds for predictions array.")
                continue

            if predict_value >= predict_value_threshold:  # Adjust the threshold as needed
                sql = f"""
                INSERT INTO `ai_predict_ontime` (`stockDate`, `StockID`, `{model_name}Predict`, `dataType`, 
                `groupKey`, onTimeRate)
                VALUES (:stock_date, :stock_id, :predict_value, :dataType, :groupKey, :onTimeRate)
                ON DUPLICATE KEY UPDATE `{model_name}Predict` = VALUES(`{model_name}Predict`), `dataType` = VALUES(`dataType`);
                """
                try:
                    connection.execute(text(sql), {
                        'stock_date': stock_date,
                        'stock_id': stock_id,
                        'predict_value': predict_value, 
                        'dataType': dbDataType,
                        'groupKey': groupKey, 
                        'onTimeRate': ontimerate
                    })
                    record_count += 1
                except Exception as e:
                    print(f"Error executing SQL for stock_id {stock_id} on {stock_date}: {e}")
        if record_count > 0:
            print(f"{model_name}/{dataType}  Total records inserted/updated: {record_count}")
        else:
            print(f"No records inserted/updated for {model_name}/{dataType}.")               


# Main function to predict once based on parameters
def predict_once(groupKey, current_date, model_name, loading_path, datatype, online=0, trainType='a', dbDataType=None):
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

    aiStage = 1
    # df = fetch_data(engine, startdate, enddate, online, srcDataType)
    if(datatype== 'ai' or datatype == 'ai2d' or datatype == 'ai3d' or datatype == 'ai4d' or datatype == 'aiL5' or datatype == 'aiYch'):
        query = fetch_ai_sql(groupKey, online, datatype)
    elif(datatype == 'aiGdn' or datatype == 'aiGdn2' ):
        query = fetch_aigdn_sql(groupKey, online, datatype)
    elif(datatype == 'ai5d' ):
        query = fetch_ai5d_sql(groupKey, online, datatype)       
    elif(datatype == 'ai6d' ):
        query = fetch_ai5d_sql(groupKey, online, datatype)      
    elif(datatype == 'aiontime' or datatype == 'aiontimeYch' ):
        query = fetch_ai5d_sql(groupKey, online, datatype)  
    elif(datatype == 'aiontime2'  ):
        query = fetch_ai5d_sql(groupKey, online, datatype)  
    # elif(datatype == 'end' ):
    #     query = fetch_end_sql(groupKey, current_date, datatype)                              
    else:
        query = fetch_sql(groupKey, online, datatype, trainType, current_date)
        # aiStage = 0 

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
        print(f"!!!!!!! {datatype} No valid data for prediction using model '{model_name}'.")
        return

    predictions = make_predictions(model, X_test, thresholds[model_name], datatype, groupKey)
    # 檢查預測結果是否為 None
    if predictions is None:
        print("!!!!!!! Predictions could not be made due to an error.")
    else:
        insert_update_predictions(engine, df, predictions, groupKey, model_name, srcDataType, srcDataType, aiStage, thresholds[model_name])


def adjstTablesOnline(groupKey):
    sqlStr = f"update `ai_params` set `forestScore` = calc_confusion_matrix_str(`forestMatrix`), `xgScore` = calc_confusion_matrix_str(`xgMatrix`) where `newParsed`= 1"
    execute_sql_command(sqlStr)

    sqlStr = f"update `ai_predict_ontime` a inner join ai_params b on a.`dataType`=b.`dataType` and b.newParsed=1 set a.fscore = b.forestScore, a.xgscore = b.xgScore where groupKey = '{groupKey}'"
    execute_sql_command(sqlStr)


# Main function to execute the script
def main(groupKey, datatype, loading_path, startdate, enddate, online=0, trainType=None, dbDataType=None):
    if trainType is None:
        ex_dataType = datatype
    else:
        ex_dataType = datatype + '_' + trainType
    model_name = 'forest'
    predict_once(groupKey, enddate, model_name, loading_path, datatype, online, trainType, dbDataType)
    model_name = 'xgboost'
    predict_once(groupKey, enddate, model_name, loading_path, datatype, online, trainType, dbDataType)
    print(f"{ex_dataType}: {model_name} Prediction completed.")


# Fetch distinct groupKey from alertlog
def fetch_group_keys(startdate, enddate=None):
    group_keys = []
    alert_dates = []
    if(enddate is None):
        enddate = datetime.now().strftime('%Y-%m-%d')
    with engine.connect() as connection:
        result = connection.execute(text(f"""SELECT distinct groupKey, alertDate FROM `alertlog` 
        where alertDate >= '{startdate}' and alertDate <= '{enddate}'
        order by groupKey """))
        # result = connection.execute(text("SELECT distinct groupKey, stockdate alertDate FROM `ai_predict_ontime` where datatype = 'ych' and stockDate = '2024-12-05' "))
        for row in result:
            group_keys.append(row[0])
            alert_dates.append(row[1])
    return group_keys, alert_dates

# deviation or amt
if __name__ == "__main__":
    ##groupKey is yyyyMMddHHmmss
    groupKey = datetime.now().strftime('%Y%m%d%H%M%S')
    current_date = datetime.now().strftime('%Y-%m-%d')
    
    sqlStr = f"select Min(alertDate) from alertlog"
    startdate = get_from_db(sqlStr).iloc[0,0]
    ###########
    # startdate = '2024-12-18'
    execute_sql_command("truncate table `ai_predict_ontime`")
    group_keys, alert_dates = fetch_group_keys(startdate)

    for groupKey, alertDate in zip(group_keys, alert_dates):
        print(f"******** Processing groupKey: {groupKey} with alertDate: {alertDate} ********")
    ###########################################
    # ###########################################

        # main(groupKey, 'ivst', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'd')     
        # main(groupKey, 'quan', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'd') 
        # main(groupKey, 'bool', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'd')
        # main(groupKey, 'ych', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'd')
      
        # main(groupKey, 'apz', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')  
        # main(groupKey, 'apz', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')  
        # main(groupKey, 'apz', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')  

        # main(groupKey, 'RFR', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')  
        # main(groupKey, 'RFR', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')  
        # main(groupKey, 'RFR', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')  
        
        # main(groupKey, 'amt', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')
        # main(groupKey, 'amt', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')
        # main(groupKey, 'amt', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')
        
        # main(groupKey, 'zhu', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')
        # main(groupKey, 'zhu', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')
        # main(groupKey, 'zhu', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')

        # main(groupKey, 'pavr', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')  
        # main(groupKey, 'pavr', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')  
        # main(groupKey, 'pavr', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')  

        # main(groupKey, 'gdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')
        # main(groupKey, 'gdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')
        # main(groupKey, 'gdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')

        # main(groupKey, 'xin', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a') 
        # main(groupKey, 'xin', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')
        # main(groupKey, 'xin', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')  

        # ###
        # main(groupKey, 'ai', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)        
        # main(groupKey, 'ai2d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 
        # main(groupKey, 'ai3d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 
        # main(groupKey, 'ai4d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 
        # main(groupKey, 'aiL5', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 
        # main(groupKey, 'aiYch', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 
        # main(groupKey, 'aiGdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)    
        # main(groupKey, 'aiGdn2', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)    

        # ###
        # main(groupKey, 'ai5d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 
        # main(groupKey, 'ai6d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)
        # main(groupKey, 'aiontime', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)
        # main(groupKey, 'aiontime2', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)        
        # main(groupKey, 'aiontimeYch', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 

    # # ###########################################
    # # ###########################################

        main(groupKey, 'ivst', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'd')     
        main(groupKey, 'quan', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'd') 
        main(groupKey, 'bool', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'd')
        main(groupKey, 'ych', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'd')       

        main(groupKey, 'apz', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')
        main(groupKey, 'apz', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')
        main(groupKey, 'apz', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')
        
        main(groupKey, 'RFR', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')
        main(groupKey, 'RFR', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')
        main(groupKey, 'RFR', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')
        
        main(groupKey, 'amt', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')
        main(groupKey, 'amt', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')
        main(groupKey, 'amt', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')
        
        main(groupKey, 'zhu', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')
        main(groupKey, 'zhu', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')
        main(groupKey, 'zhu', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')

        main(groupKey, 'pavr', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')  
        main(groupKey, 'pavr', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')  
        main(groupKey, 'pavr', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')  

        main(groupKey, 'gdn', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a')
        main(groupKey, 'gdn', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')
        main(groupKey, 'gdn', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')

        main(groupKey, 'xin', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'a') 
        main(groupKey, 'xin', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'b')
        main(groupKey, 'xin', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1, 'c')  

        ###
        main(groupKey, 'ai', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)        
        main(groupKey, 'ai2d', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 
        main(groupKey, 'ai3d', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 
        main(groupKey, 'ai4d', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 
        main(groupKey, 'aiL5', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 
        main(groupKey, 'aiGdn', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)    
        main(groupKey, 'aiGdn2','F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)    
        main(groupKey, 'aiYch', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)  

        ##
        main(groupKey, 'ai5d', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1) 
        main(groupKey, 'ai6d', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)
        main(groupKey, 'aiontime', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)
        main(groupKey, 'aiontime2', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)
        main(groupKey, 'aiontimeYch', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', alertDate, 1)
    
    ################################################################################
    ################################################################################

    adjstTablesOnline(groupKey)
    sqlStr = f"""update alertlog a 
     inner join (select `Log_ID` 
     from alertlog b where alertDate = '{current_date}' and groupKey is null) b 
     set a.`groupKey` = '{groupKey}' where b.`Log_ID` = a.`Log_ID`"""
    execute_sql_command(sqlStr)


