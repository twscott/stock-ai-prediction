from sqlalchemy import create_engine, text
import pandas as pd
import pickle
import sys
import os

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
    threshold_query = f"SELECT `forestthreshold`, `xgthreshold` FROM `ai_params` WHERE `DataType`='{dataType}' ORDER BY `stockDate` LIMIT 1;"
    thresholds = pd.read_sql(threshold_query, engine).iloc[0]
    return thresholds['forestthreshold'], thresholds['xgthreshold']

# Function to fetch data from the database with date as a parameter
def fetch_data(engine, date):
    query = """
    SELECT b.stockid, a.alertDate AS stockDate, 
          a.`maxPAR` s0maxPAR, a.`maxAmt` s0maxAmt, a.posAmtCnt s0pAmt, a.negAmtCnt s0nAmt, a.paRatePosCnt s0pAmt2, a.paRateNegCnt s0nAmt2, 
         (a.`panVol50CntPos` * 3 + a.`panVol50CntNeg` - a.`panVol5CntPos` * 3 - a.`panVol5CntNeg`) S0zhujin, 
           
         f.`maxPAR` s1maxPAR, f.`maxAmt` s1maxAmt, f.posAmtCnt s1pAmt, f.negAmtCnt s1nAmt,
         f.paRatePosCnt s1pAmt2, f.paRateNegCnt s1nAmt2,
         (f.`panVol50CntPos` * 3 + f.`panVol50CntNeg` - f.`panVol5CntPos` * 3 - f.`panVol5CntNeg`) S1zhujin , 
       
         g.accLastVolRate slop20, g.accBoolRate slop60,  
         PriceRate(g.HPrice - g.StockPrice , g.StockPrice) HRate, PriceRate(g.StockPrice - g.LPrice, g.StockPrice) LRate, 
         priceRate(g.StockPrice, g.MA5) guai5 , priceRate(g.StockPrice, g.MA10) guai10, 
         priceRate(g.StockPrice, g.MA20) guai20 , priceRate(g.StockPrice, g.MASeason) guai60,
         g.kShadow, g.lastVolRate, g.avg5VolRate, 
    
         g.StockDiffRate, g.jumpKong s1jumpKong , b.jumpKong s0jumpKong , 
         RFR(b.instantRise,b.messRise,b.instantFall,b.messFall) s0RFR, 
         RFR(g.instantRise,g.messRise,g.instantFall,g.messFall) s1RFR, 
         PriceRate(b.OpenPriec, b.lastPrice) S0OenpRrice, 
         PriceRate(g.OpenPriec, g.lastPrice) S1PriceRate 
     FROM `alertlist` a 
     INNER JOIN tradeData b ON a.stockid = b.stockid AND a.alertDate = b.TransDate  
     INNER JOIN alertList f ON f.stockid = a.stockid AND f.alertDate = b.lastDate 
     INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate 
     WHERE a.alertDate = :date 
    """
    return pd.read_sql(text(query), engine, params={'date': date})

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
def make_predictions(model, X_test, threshold):
    return (model.predict_proba(X_test)[:, 1] >= float(threshold)).astype(int)

# Function to insert predictions into the database
def insert_update_predictions(engine, df, predictions, model_name, dataType):
    with engine.connect() as connection:
        for index, row in df.iterrows():
            stock_date = row['stockDate']
            stock_id = row['stockid']
            predict_value = predictions[index]

            if predict_value == 1:
                sql = f"""
                INSERT INTO `ai_predict` (`stockDate`, `StockID`, `{model_name}Predict`, `dataType`)
                VALUES (:stock_date, :stock_id, :predict_value, :dataType)
                ON DUPLICATE KEY UPDATE `{model_name}Predict` = VALUES(`{model_name}Predict`), `dataType` = VALUES(`dataType`);
                """
                connection.execute(text(sql), {
                    'stock_date': stock_date,
                    'stock_id': stock_id,
                    'predict_value': predict_value, 
                    'dataType': dataType
                })

# Main function to predict once based on parameters
def predict_once(date, model_name, loading_path, datytype):
    forest_threshold, xg_threshold = fetch_thresholds(engine, datytype)
    thresholds = {'forest': forest_threshold, 'xgboost': xg_threshold}

    if model_name not in thresholds or thresholds[model_name] == 0:
        print(f"Model '{model_name}' not found or threshold is zero.")
        return

    model_file = f"{datytype}_{model_name}_model.pkl"
    model = load_model(model_file, loading_path)

    if model is None:
        print(f"Error loading {model_file}: Model file '{model_file}' not found.")
        return

    df = fetch_data(engine, date)

    if df.empty:
        print("No data fetched from the database.")
        return

    X_test = prepare_data(df, model)
    if X_test.empty:
        print(f"No valid data for prediction using model '{model_name}'.")
        return

    predictions = make_predictions(model, X_test, thresholds[model_name])
    insert_update_predictions(engine, df, predictions, model_name, datytype)

# Main function to execute the script
def main(datytype, loading_path, date):
    #model_name = f'forest_model'
    model_name = f'forest'
    predict_once(date, model_name, loading_path, datytype)
    #model_name = f'xgboost_model'
    model_name = f'xgboost'
    predict_once(date, model_name, loading_path, datytype)

if __name__ == "__main__":
    main('deviation', 'F:/scott_home/MyStock/pythonTool', '2024-08-02')