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

# ai or ai2d
def fetch_ai_sql(online=0, datatype='ai'):
    command = """
            SELECT a.stockid, g.alertDate stockDate, 
        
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
        
            g.maxAmt AS maxAmt,
        g.posAmtCnt - g.negAmtCnt AS amtDiff,
        g.paRatePosCnt - g.paRateNegCnt AS zhuDiff,
        (g.panVol50CntPos * 3 + g.panVol5CntPos - g.panVol50CntNeg * 3 - g.panVol5CntNeg) AS S0zhujin,
        CASE a.StockType
            WHEN '上市' THEN (TSEUP / (TSEUP + TSEDN))
            WHEN '上櫃' THEN (OTCUP / (OTCUP + OTCDN))
            WHEN '興櫃' THEN (XINUP / (XINUP + XINDN))
            ELSE 0.5
        END AS dapanrate

        FROM tradedata a 
        INNER JOIN ai_predict p ON a.StockID = p.StockID and a.TransDate = p.StockDate 
        AND p.dataType in ('amt', 'pavr', 'zhu', 'bool', 'ivst', 'quan', 'apz', 'ych', 'RFR') 

        LEFT JOIN ai_predict b ON a.lastDate = b.stockDate AND b.StockID = a.StockID 
        AND b.dataType = 'amt'
    """
    
    if datatype == 'ai2d':
        command += "AND b.xgboostPredict + b.forestPredict > 0.6 "
    
    command += """
        LEFT JOIN ai_predict c ON a.lastDate = c.stockDate 
        AND c.StockID = a.StockID AND c.dataType = 'pavr'
    """
    
    if datatype == 'ai2d':
        command += "AND c.xgboostPredict + c.forestPredict > 0.6 "
    
    command += """
        LEFT JOIN ai_predict d ON a.lastDate = d.stockDate 
        AND d.StockID = a.StockID AND d.dataType = 'zhu'
    """
    
    if datatype == 'ai2d':
        command += "AND d.xgboostPredict + d.forestPredict > 0.6 "
    
    command += """
        LEFT JOIN ai_predict e ON a.lastDate = e.stockDate
         AND e.StockID = a.StockID AND e.dataType = 'bool'
    """
    
    if datatype == 'ai2d':
        command += "AND e.xgboostPredict + e.forestPredict > 0.6 "
    
    command += """
        LEFT JOIN ai_predict f ON a.lastDate = f.stockDate 
        AND f.StockID = a.StockID AND f.dataType = 'ivst'
    """
    
    if datatype == 'ai2d':
        command += "AND f.xgboostPredict + f.forestPredict > 0.6 "
    
    command += """
        LEFT JOIN ai_predict i ON a.lastDate = i.stockDate 
        AND i.StockID = a.StockID AND i.dataType = 'quan'
    """
    
    if datatype == 'ai2d':
        command += "AND i.xgboostPredict + i.forestPredict > 0.6 "

    command += """
        LEFT JOIN ai_predict h ON a.lastDate = h.stockDate AND h.StockID = a.StockID AND h.dataType = 'apz'
    """
    if datatype == 'ai2d':
        command += "AND h.xgboostPredict + h.forestPredict > 0.6 "

    command += """
        LEFT JOIN ai_predict m ON a.lastDate = m.stockDate AND m.StockID = a.StockID AND m.dataType = 'RFR'
    """
    if datatype == 'ai2d':
        command += "AND m.xgboostPredict + m.forestPredict > 0.6 "

    if datatype == 'aiYch':
        command += """
            Inner JOIN ai_predict k ON a.lastDate = k.stockDate AND k.StockID = a.StockID AND k.dataType = 'ych'
        """
    else:
        command += """
            LEFT JOIN ai_predict k ON a.lastDate = k.stockDate AND k.StockID = a.StockID AND k.dataType = 'ych'
        """
        if datatype == 'ai2d':
            command += "AND k.xgboostPredict + k.forestPredict > 0.6 "
    command += """
        Left JOIN alertList g ON g.alertDate = a.lastDate 
        AND g.StockID = a.StockID 
    """

    # if datatype in ['aiGdn', 'aiGdn2']:
    if datatype == 'aiGdn' or datatype == 'aiGdn2' or datatype == 'aiL5' or datatype == 'aiYch':
        command += """
        LEFT JOIN ai_predict j ON a.lastDate = j.stockDate AND j.StockID = a.StockID 
        AND j.dataType = 'gdn' 
        """
    # else:
    #     command += "Inner JOIN alertList g ON g.alertDate = a.lastDate AND g.StockID = a.StockID "
    
    command += """
        INNER JOIN dapan x ON x.dapanDate = a.lastDate
        INNER JOIN tradeData z ON z.transDate = a.lastDate AND z.StockID = a.StockID
    """
    
    # if datatype in ['ai2d', 'aiGdn2']:
    if datatype == 'ai2d':
        command += "INNER JOIN tradeData y ON y.lastDate = a.TransDate AND y.StockID = a.StockID "
    
    if datatype == 'aiGdn' or datatype == 'aiGdn2' or datatype == 'aiL5' or datatype == 'aiYch':
        command += """
        WHERE 
        (IFNULL(b.forestPredict, 0) + IFNULL(b.xgboostPredict, 0) +
        IFNULL(c.forestPredict, 0) + IFNULL(c.xgboostPredict, 0) +  
        IFNULL(d.forestPredict, 0) + IFNULL(d.xgboostPredict, 0) +
        IFNULL(e.forestPredict, 0) + IFNULL(e.xgboostPredict, 0) + 
        IFNULL(f.forestPredict, 0) + IFNULL(f.xgboostPredict, 0) +
        IFNULL(i.forestPredict, 0) + IFNULL(i.xgboostPredict, 0) + 
        IFNULL(h.forestPredict, 0) + IFNULL(h.xgboostPredict, 0) + 
        IFNULL(k.forestPredict, 0) + IFNULL(k.xgboostPredict, 0) ) > 0  
        """
    elif datatype != 'ai3d':
        command += """
        WHERE
        (IFNULL(b.forestPredict, 0) + IFNULL(b.xgboostPredict, 0) + IFNULL(d.forestPredict, 0) + IFNULL(d.xgboostPredict, 0) +
        IFNULL(e.forestPredict, 0) + IFNULL(e.xgboostPredict, 0) + IFNULL(f.forestPredict, 0) + IFNULL(f.xgboostPredict, 0) +
        IFNULL(c.forestPredict, 0) + IFNULL(c.xgboostPredict, 0) + IFNULL(i.forestPredict, 0) + IFNULL(i.xgboostPredict, 0) + 
        IFNULL(h.forestPredict, 0) + IFNULL(h.xgboostPredict, 0) + 
        IFNULL(k.forestPredict, 0) + IFNULL(k.xgboostPredict, 0) ) > 0  
        """
    else:
        command += """
        WHERE  
        ((b.dataType = 'amt' AND (b.xgboostPredict + b.forestPredict) >= 0.8) OR 
        (c.dataType = 'pavr' AND (c.xgboostPredict + c.forestPredict) >= 0.8) OR
        (d.dataType = 'zhu' AND d.xgboostPredict + d.forestPredict >= 0.8) OR
        (e.dataType = 'bool' AND e.xgboostPredict + e.forestPredict>= 0.8) OR
        (f.dataType = 'ivst' AND f.xgboostPredict + f.forestPredict >= 0.8) OR
        (h.dataType = 'apz' AND m.xgboostPredict + m.forestPredict >= 0.8) OR            
        (h.dataType = 'RFR' AND h.xgboostPredict + h.forestPredict >= 0.8) OR  
        (k.dataType = 'ych' AND k.xgboostPredict + k.forestPredict >= 0.8) OR            
        (i.dataType = 'quan' AND i.xgboostPredict + i.forestPredict >= 0.8) )
        """
    if datatype == 'ai4d':  #今天已經漲超過4%
        command += """   AND z.stockDiffRate >= 4 """
    elif datatype == 'aiL5': 
        command += """ AND z.stockDiffRate <= 5 """         
    return command

# aiGdn, aiGdn2
def fetch_aigdn_sql(datatype='aiGdn'):   
    command = """
        SELECT a.stockid, a.StockDate stockDate, 
        # z.stockDiffRate as StockDiffRate,  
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

        IFNULL(h.`forestPredict`, 0) AS apz_forest, 
        IFNULL(h.`xgboostPredict`, 0) AS apz_xg,
        IFNULL(h.`fscore`, 0) * IFNULL(h.`forestPredict`, 0) + IFNULL(h.`xgscore`, 0) * IFNULL(h.`xgboostPredict`, 0) AS apz_score,
        
        IFNULL(m.`forestPredict`, 0) AS rfr_forest, 
        IFNULL(m.`xgboostPredict`, 0) AS rfr_xg,
        IFNULL(m.`fscore`, 0) * IFNULL(m.`forestPredict`, 0) + IFNULL(m.`xgscore`, 0) * IFNULL(m.`xgboostPredict`, 0) AS rfr_score,
		
        IFNULL(k.forestPredict, 0) AS ych_forest, 
        IFNULL(k.xgboostPredict, 0) AS ych_xg,
        IFNULL(k.fscore, 0) * IFNULL(k.forestPredict, 0) + IFNULL(k.xgscore, 0) * IFNULL(k.xgboostPredict, 0) AS ych_score,
    
        IFNULL(j.`forestPredict`, 0) AS gdn_forest, 
        IFNULL(j.`xgboostPredict`, 0) AS gdn_xg, 
        IFNULL(j.`forestPredict`, 0) * IFNULL(j.`fscore`, 0) * IFNULL(j.`xgboostPredict`, 0) + IFNULL(j.`xgscore`, 0) AS gdn_score, 
        
        g.`maxAmt` maxAmt,
        g.posAmtCnt - g.negAmtCnt amtDiff,
        g.paRatePosCnt - g.paRateNegCnt zhuDiff,
        (g.`panVol50CntPos` * 3 + g.`panVol5CntPos` - g.`panVol50CntNeg` * 3 - g.`panVol5CntNeg`) S0zhujin, 
        CASE z.StockType 
            WHEN '上市' THEN (TSEUP / (TSEUP + TSEDN)) 
            WHEN '上櫃' THEN (OTCUP / (OTCUP + OTCDN)) 
            WHEN '興櫃' THEN (XINUP / (XINUP + XINDN)) 
            ELSE 0.5 
        END AS dapanrate 
        
        # a 明天(預測日)， 其他:今天 b:amt, c:pavr, d:zhu, e:bool, f:ivst, i:quan, j:gdn 
        FROM ai_predict a 
        INNER JOIN tradedata z ON a.stockId = z.stockid AND a.stockDate = z.transDate 
        INNER JOIN ai_predict p ON a.StockID = p.StockID AND a.StockDate = p.StockDate 
        AND p.dataType IN ('amt', 'pavr', 'zhu', 'bool', 'ivst', 'quan', 'gdn', 'RFR', 'apz', 'ych') 

        LEFT JOIN ai_predict b ON a.stockDate = b.stockDate AND b.StockID = a.StockID 
        AND b.dataType = 'amt' 
        
        LEFT JOIN ai_predict c ON a.stockDate = c.stockDate AND c.StockID = a.StockID 
        AND c.dataType = 'pavr' 

        LEFT JOIN ai_predict d ON a.stockDate = d.stockDate AND d.StockID = a.StockID 
        AND d.dataType = 'zhu' 

        LEFT JOIN ai_predict e ON a.stockDate = e.stockDate AND e.StockID = a.StockID 
        AND e.dataType = 'bool' 

        LEFT JOIN ai_predict f ON a.stockDate = f.stockDate AND f.StockID = a.StockID 
        AND f.dataType = 'ivst' 

        LEFT JOIN ai_predict i ON a.stockDate = i.stockDate AND i.StockID = a.StockID 
        AND i.dataType = 'quan' 
        
        LEFT JOIN ai_predict h ON a.stockDate = h.stockDate AND h.StockID = a.StockID
        AND h.dataType = 'apz'

        LEFT JOIN ai_predict m ON a.stockDate = m.stockDate AND m.StockID = a.StockID
        AND m.dataType = 'RFR'
        
        LEFT JOIN ai_predict k ON a.stockDate = k.stockDate AND k.StockID = a.StockID
        AND k.dataType = 'ych'

        LEFT JOIN ai_predict j ON a.stockDate = j.stockDate AND j.StockID = a.StockID 
        AND j.dataType = 'gdn' 
               
        LEFT JOIN alertList g ON g.alertDate = a.stockDate AND g.StockID = a.StockID
        INNER JOIN dapan x ON x.dapanDate = a.stockDate
        WHERE a.dataType IN ('amt', 'pavr', 'zhu', 'bool', 'ivst', 'quan', 'gdn', 'apz', 'RFR','gdn', 'ych') 
        ORDER BY a.stockDate """ 
        
    return command
# 從資料庫中讀取資料
# def get_from_db(command, start_date, end_date):
#     conn = get_sql_connection()
#     if conn is None:
#         raise ConnectionError("Failed to connect to the database.")
#     df = pd.read_sql(command, conn)
#     return df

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

# def fetch_data(engine, startdate, enddate, online=0, datatype='amt', trainType='a'):    
#     conn = get_sql_connection()
#     if conn is None:
#         raise ConnectionError("Failed to connect to the database.")
#     if(datatype== 'ai' or datatype == 'ai2d' or datatype == 'ai3d' or datatype == 'ai4d' or datatype == 'aiL5' or datatype == 'aiYch'):
#         query = fetch_ai_sql(online, datatype)
#     elif(datatype == 'aiGdn' or datatype == 'aiGdn2'):
#         query = fetch_aigdn_sql()

#     df = pd.read_sql(command, conn)
#     return df

# Function to prepare data for model prediction
# def prepare_data(df, model):
#     X_test = df.drop(['stockid', 'stockDate'], axis=1)
#     X_test = X_test.apply(pd.to_numeric, errors='coerce')

#     if hasattr(model, 'get_booster'):
#         missing_features = [feature for feature in model.get_booster().feature_names if feature not in X_test.columns]
#         for feature in missing_features:
#             X_test[feature] = 0
#         X_test = X_test[model.get_booster().feature_names]
    
#     return X_test

def prepare_data(df, model):
    # Drop irrelevant columns and convert remaining data to numeric
    X_test = df.drop(['stockid', 'stockDate'], axis=1)
    X_test = X_test.apply(pd.to_numeric, errors='coerce')

    # Check if the model has a 'get_booster' method (XGBoost models)
    if hasattr(model, 'get_booster'):
        booster = model.get_booster()
        feature_names = booster.feature_names
        
        if feature_names is not None:
            # Identify missing features
            missing_features = [feature for feature in feature_names if feature not in X_test.columns]
            # Add missing features as columns filled with 0
            for feature in missing_features:
                X_test[feature] = 0
            # Reorder columns to match the model's feature names
            X_test = X_test[feature_names]
        else:
            print("Warning: Model's booster does not have feature names. Proceeding with available columns.")
    
    # If the model doesn't have 'get_booster', handle it as a generic model
    elif hasattr(model, 'feature_names_in_'):
        # Some other models, like scikit-learn models, use 'feature_names_in_'
        feature_names = model.feature_names_in_
        missing_features = [feature for feature in feature_names if feature not in X_test.columns]
        
        for feature in missing_features:
            X_test[feature] = 0
        X_test = X_test[feature_names]
    
    else:
        raise ValueError("Model does not have a booster or feature names attribute.")
    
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
def insert_update_predictions(engine, df, predictions, model_name, dataType, dbDataType=None, threshold=0.5):
    if dbDataType is None:
        dbDataType = dataType
    record_count = 0
    if(threshold < 0.5) :
        threshold = 0.5

    with engine.connect() as connection:
        for index, row in df.iterrows():
            stock_date = row['stockDate']
            stock_id = row['stockid']
            try:
                predict_value = predictions[index]
            except IndexError:
                print(f"Index {index} out of bounds for predictions array.")
                continue

            if predict_value >= threshold:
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
                    record_count += 1
                except Exception as e:
                    print(f"Error executing SQL for stock_id {stock_id} on {stock_date}: {e}")
    if record_count > 0:
        print(f"{model_name}/{dataType}  Total records inserted/updated: {record_count}")
    else:
        print(f"{model_name}/{dataType}  Total records inserted/updated:  0 ")

# Main function to predict once based on parameters
def predict_once(startdate, enddate, model_name, loading_path, datatype, online=0, trainType=None, dbDataType=None):
    #forest_threshold, xg_threshold = fetch_thresholds(engine, datatype)
    srcDataType = datatype

    if(dbDataType=='myGdn'):
        datatype = 'gdn'
    else:
        datatype = datatype

    if(trainType == None):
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
    if(datatype== 'ai' or datatype == 'ai2d' or datatype == 'ai3d' or datatype == 'ai4d' or datatype == 'aiL5'  or datatype == 'aiYch'):
        query = fetch_ai_sql(online, datatype) 
        df = get_from_db(query, '2022-7-1', '2022-12-6')
    elif(datatype == 'aiGdn' or datatype == 'aiGdn2'):
        query = fetch_aigdn_sql()
        df = get_from_db_bool(query, '2022-7-1', '2022-12-6')


    if df.empty:
        print(f"{srcDataType}:No data fetched from the database. ")
        return
    
        
    X_test = prepare_data(df, model)
    if X_test.empty:
        print(f"No valid data for prediction using model '{model_name}'.")
        return

    predictions = make_predictions(model, X_test, thresholds[model_name])
    # 檢查預測結果是否為 None
    if predictions is None:
        print("Predictions could not be made due to an error.")
    else:
        insert_update_predictions(engine, df, predictions, model_name, srcDataType, dbDataType, thresholds[model_name])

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
def main(datatype, loading_path, startdate, enddate, online=0, trainType = None , dbDataType=None):
    if(trainType == None):
        ex_dataType = datatype
    else:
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
    sqlStr = f"delete from `ai_predict` where `dataType` in ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiL5',  'aiGdn', 'aiGdn2', 'aiYch') "
    execute_sql_command(sqlStr)
    sqlStr = f"update `ai_params` set `forestScore`= calc_confusion_matrix_str(`forestMatrix`), `xgScore` = calc_confusion_matrix_str(`xgMatrix`)"
    execute_sql_command(sqlStr)
   
    ##################################################
    # ##---------------------------------------------------------------------------------
    # main('aiYch', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)        
    # main('ai', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)        
    # main('ai2d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    # main('ai3d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    # main('ai4d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    # main('aiL5', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    # main('aiGdn', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)    
    # main('aiGdn2', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)    
    
    ###########################################
    
    ##---------------------------------------------------------------------------------
    main('aiYch', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)    
    main('aiGdn', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)    
    main('aiGdn2', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)        
    main('ai', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0)        
    main('ai2d', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    main('ai3d', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    main('ai4d', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    main('aiL5', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    ###########################################
     
    call_adjust_tables()
