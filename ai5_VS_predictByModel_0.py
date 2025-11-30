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
    """加载模型的函数"""
    model_path = os.path.join(loading_path, model_file)
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model file not found: {model_path}")
    with open(model_path, 'rb') as f:
        model = pickle.load(f)
    return model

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

def fetch_ai5d_sql(online=0, datatype='ai5d'):
    if datatype == 'ai5d':
        command = """
        SELECT a.`stockid`, a.`stockDate`, 
        IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
        IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
        IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
        IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
        IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
        
        IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
        IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
        
        priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), priceRate(h.StockPrice, h.MA20) , 
        priceRate(h.StockPrice,h.MASeason), if(h.EPS is null, 0,1 ), h.turnoverRate 
        
        FROM `ai_predict` a 
        LEFT JOIN ai_predict c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' 
        LEFT JOIN ai_predict d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' 
        LEFT JOIN ai_predict e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' 
        LEFT JOIN ai_predict f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' 
        LEFT JOIN ai_predict f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' 
        
        LEFT JOIN ai_predict g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' 
        LEFT JOIN ai_predict k ON a.`AI_ID`=k.`AI_ID` AND g.dataType = 'ych' 
        INNER JOIN tradeData b ON a.stockid = b.stockid AND a.stockDate = b.transDate 
        Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.lastDate  
        WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiL5', 'aiGdn2', 'ych') 
        ORDER BY a.stockDate, a.stockid     
        """
    elif datatype == 'ai6d':
        command = """
        SELECT a.`stockid`, a.`stockDate`, 
        IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
        IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
        IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
        IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
        IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
        
        IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
        IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
        
        priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), priceRate(h.StockPrice, h.MA20) , 
        priceRate(h.StockPrice,h.MASeason), if(h.EPS is null, 0,1 ), h.turnoverRate 
        
        FROM `ai_predict` a 
        LEFT JOIN ai_predict c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict >= 0.75
        LEFT JOIN ai_predict d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict >= 0.75
        LEFT JOIN ai_predict e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict >= 0.75
        LEFT JOIN ai_predict f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict >= 0.75
        LEFT JOIN ai_predict f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' and f1.xgboostPredict >= 0.75
        
        LEFT JOIN ai_predict g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict >= 0.75
        LEFT JOIN ai_predict k ON a.`AI_ID`=k.`AI_ID` AND g.dataType = 'ych' and k.xgboostPredict >= 0.75 
        
        INNER JOIN tradeData b ON a.stockid = b.stockid AND a.stockDate = b.transDate 
        Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.lastDate
        WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiL5', 'aiGdn2', 'ych') 
        ORDER BY a.stockDate, a.stockid     
        """
    elif(datatype=='aiontime'):
        command = f"""
        SELECT a.`stockid`, a.`stockDate`, 
        IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
        IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
        IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
        IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
        IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
        
        IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
        IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
        
        priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), priceRate(h.StockPrice, h.MA20) , 
        priceRate(h.StockPrice,h.MASeason), if(h.EPS is null, 0,1 ), h.turnoverRate 
        FROM `ai_predict` a 
        LEFT JOIN ai_predict c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict + c.forestPredict >= 1.2
        LEFT JOIN ai_predict d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict + d.forestPredict >= 1.2
        LEFT JOIN ai_predict e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict + e.forestPredict >= 1.2
        LEFT JOIN ai_predict f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict + f.forestPredict >= 1.2
        LEFT JOIN ai_predict f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' and f1.xgboostPredict + f1.forestPredict >= 1.2
        
        LEFT JOIN ai_predict g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict + g.forestPredict >= 1.2
        LEFT JOIN ai_predict k ON a.`AI_ID`=k.`AI_ID` AND g.dataType = 'ych' and k.xgboostPredict + k.forestPredict >= 1.2
        INNER JOIN tradeData b ON a.stockid = b.stockid AND a.stockDate = b.transDate 
        Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.lastDate
        WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiL5', 'aiGdn2', 'ych') 
        ORDER BY a.stockDate, a.stockid      
    """    
    elif(datatype=='aiontime2'):
        command = f"""
	    SELECT a.`stockid`, a.`stockDate`, 
        IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
        IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
        IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
        IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
        IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
        
        IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
        IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
        
        priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), priceRate(h.StockPrice, h.MA20) , 
        priceRate(h.StockPrice,h.MASeason), if(h.EPS is null, 0,1 ), h.turnoverRate 
        FROM `ai_predict` a 
        LEFT JOIN ai_predict c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict + c.forestPredict >= 1
        LEFT JOIN ai_predict d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict + d.forestPredict >= 1
        LEFT JOIN ai_predict e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict + e.forestPredict >= 1
        LEFT JOIN ai_predict f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict + f.forestPredict >= 1
        LEFT JOIN ai_predict f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' and f1.xgboostPredict + f1.forestPredict >= 1
        
        LEFT JOIN ai_predict g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict + g.forestPredict >= 1
        LEFT JOIN ai_predict k ON a.`AI_ID`=k.`AI_ID` AND g.dataType = 'ych' and k.xgboostPredict + k.forestPredict >= 1
        INNER JOIN tradeData b ON a.stockid = b.stockid AND a.stockDate = b.transDate 
        Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.lastDate
        WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiL5', 'aiGdn2', 'ych') 
        ORDER BY a.stockDate, a.stockid    
    """                            
    elif(datatype=='aiontimeYch'): # 本日 正 dataType 種類 >= 3 種
        command = f"""
                SELECT a.`stockid`, a.`stockDate`, 
                IFNull(c.forestPredict, 0) AS forestPredict_c, IFNull(c.xgboostPredict, 0) AS xgboostPredict_c, 
                IFNull(d.forestPredict, 0) AS forestPredict_d, IFNull(d.xgboostPredict, 0) AS xgboostPredict_d, 
                IFNull(e.forestPredict, 0) AS forestPredict_e, IFNull(e.xgboostPredict, 0) AS xgboostPredict_e, 
                IFNull(f.forestPredict, 0) AS forestPredict_f, IFNull(f.xgboostPredict, 0) AS xgboostPredict_f, 
                IFNull(f1.forestPredict, 0) AS forestPredict_f1, IFNull(f1.xgboostPredict, 0) AS xgboostPredict_f1, 
                
                IFNull(g.forestPredict, 0) AS forestPredict_g, IFNull(g.xgboostPredict, 0) AS xgboostPredict_g, 
                IFNull(k.forestPredict, 0) AS forestPredict_k, IFNull(k.xgboostPredict, 0) AS xgboostPredict_k, 
                
                priceRate(h.StockPrice, h.MA5), priceRate(h.StockPrice, h.MA10), 
                priceRate(h.StockPrice, h.MA20) , priceRate(h.StockPrice,h.MASeason), 
                if(h.EPS is null, 0,1 ) , h.turnoverRate , b.d0 , 
                (i.vol/i.Mv5) mv5R,  (i.vol/i.Mv14) mv14R,  (i.vol/i.Mv35) mv35R 
                
                FROM `ai_predict` a 
                LEFT JOIN ai_predict c ON a.`AI_ID`=c.`AI_ID` AND c.dataType = 'ai' and c.xgboostPredict + c.forestPredict >= 1
                LEFT JOIN ai_predict d ON a.`AI_ID`=d.`AI_ID` AND d.dataType = 'ai2d' and d.xgboostPredict + d.forestPredict >= 1
                LEFT JOIN ai_predict e ON a.`AI_ID`=e.`AI_ID` AND e.dataType = 'ai3d' and e.xgboostPredict + e.forestPredict >= 1
                LEFT JOIN ai_predict f ON a.`AI_ID`=f.`AI_ID` AND f.dataType = 'ai4d' and f.xgboostPredict + f.forestPredict >= 1
                LEFT JOIN ai_predict f1 ON a.`AI_ID`=f1.`AI_ID` AND f1.dataType = 'aiL5' and f1.xgboostPredict + f1.forestPredict >= 1
                
                LEFT JOIN ai_predict g ON a.`AI_ID`=g.`AI_ID` AND g.dataType = 'aiGdn2' and g.xgboostPredict + g.forestPredict >= 1 
                Inner JOIN ai_predict k ON a.`AI_ID`=k.`AI_ID` AND k.dataType = 'ych' 
                INNER JOIN ai5days b ON a.stockid = b.stockid AND a.stockDate = b.stockDate 
                Inner Join tradeData h on h.stockid = a.stockid and h.transDate = b.d0Date 
                inner join stock60days i on i.stockid = a.stockid and i.stockDate = b.d0Date 
                WHERE a.dataType IN ('ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'aiGdn', 'ych') 
                ORDER BY a.stockDate, a.stockid;   
    """                         
    return command

# 從資料庫中讀取資料
def get_from_db(command, start_date, end_date):
    df = pd.read_sql(command, engine)
    return df

def get_from_db_bool(command, start_date, end_date):
    conn = get_sql_connection()
    if conn is None:
        raise ConnectionError("Failed to connect to the database.")
    df = pd.read_sql(command, conn)
    return df

def fetch_data(engine, startdate, enddate, online=0, datatype='amt', trainType='a'):    
    conn = get_sql_connection()
    if conn is None:
        raise ConnectionError("Failed to connect to the database.")
    if datatype in ['ai', 'ai2d']:
        command = fetch_ai5d_sql(online, datatype)
    elif datatype in ['aiGdn', 'aiGdn2']:
        command = fetch_ai5d_sql(online, datatype)

    df = pd.read_sql(command, conn)
    return df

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

def make_predictions(model, X_test, threshold):
    try:
        # predictions = model.predict_proba(X_test)[:, 1] / float(threshold)
        predictions = model.predict_proba(X_test)[:, 1]
        return predictions
    except Exception as e:
        print(f"Error making predictions: {e}")
        return None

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
        print(f"No records inserted/updated for {model_name}/{dataType}.")           

def predict_once(startdate, enddate, model_name, loading_path, datatype, online=0, trainType=None, dbDataType=None):
    srcDataType = datatype

    if dbDataType == 'myGdn':
        datatype = 'gdn'
    else:
        datatype = datatype

    if trainType is None:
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

    if model_name == 'deep_learning':
        model_file = f"{ex_dataType}_{model_name}_model.keras"
    else:
        model_file = f"{ex_dataType}_{model_name}_model.pkl"
    
    try:
        model = load_model(model_file, loading_path)
    except FileNotFoundError as e:
        print(e)
        return

    # 构建查询并从数据库获取数据
    if datatype in ['ai', 'ai2d', 'ai3d', 'ai4d', 'aiL5']:
        query = fetch_ai_sql(online, datatype)
    elif datatype in ['aiGdn', 'aiGdn2']:
        query = fetch_aigdn_sql()
    elif datatype in ['ai5d', 'ai6d', 'aiontime', 'aiontime2', 'aiontimeYch']:
        query = fetch_ai5d_sql(online, datatype)
    else:
        print(f"Unknown datatype: {datatype}")
        return

    # Initialize a cache for queries
    query_cache = {}

    def fetch_data_from_db(query, startdate, enddate):
        """从数据库获取数据并缓存"""
        cache_key = (query, startdate, enddate)
        if cache_key in query_cache:
            return query_cache[cache_key]
        df = pd.read_sql(query, engine)
        query_cache[cache_key] = df
        return df

    df = fetch_data_from_db(query, startdate, enddate)

    if df.empty:
        print(f"{srcDataType}: No data fetched from the database.")
        return

    X_test = prepare_data(df, model)
    if X_test.empty:
        print(f"No valid data for prediction using model '{model_name}'.")
        return

    predictions = make_predictions(model, X_test, thresholds[model_name])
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

def main(datatype, loading_path, startdate, enddate, online=0, trainType=None, dbDataType=None):
    if trainType is None:
        ex_dataType = datatype
    else:
        ex_dataType = datatype + '_' + trainType 
    model_name = 'forest'
    predict_once(startdate, enddate, model_name, loading_path, datatype, online, trainType, dbDataType)
    model_name = 'xgboost'
    predict_once(startdate, enddate, model_name, loading_path, datatype, online, trainType, dbDataType)
    print(f"{ex_dataType}: {model_name} Prediction completed.")


# deviation or amt
if __name__ == "__main__":
    current_date = datetime.now().strftime('%Y-%m-%d')
    sqlStr = f"delete from `ai_predict` where `dataType` in ('ai5d', 'ai6d', 'aiontime', 'aiontime2', 'aiontimeYch') "
    execute_sql_command(sqlStr)
    sqlStr = f"update `ai_params` set `forestScore`= calc_confusion_matrix_str(`forestMatrix`), `xgScore` = calc_confusion_matrix_str(`xgMatrix`)"
    execute_sql_command(sqlStr)
    ##################################################
    # ##---------------------------------------------------------------------------------
    # main('ai5d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    # main('ai6d', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    # main('aiontime', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    # main('aiontime2', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    # main('aiontimeYch', 'D:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    call_adjust_tables()
    ###########################################
    
    ##---------------------------------------------------------------------------------
    main('ai5d', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    main('ai6d', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    main('aiontime', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    main('aiontime2', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    main('aiontimeYch', 'F:\scott_home\MyStock\pythonTool', '2024-05-20', current_date, 0) 
    # call_adjust_tables()
