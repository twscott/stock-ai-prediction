from sqlalchemy import create_engine, text
import pandas as pd
import pickle
import time

# Database configuration
db_config = {
        "host": "127.0.0.1",
        "port": 3306,
        "user": "root",
        "password": "",
        "db": "sst",
        "charset": "utf8",
        "database":"sst"
}

# Create SQLAlchemy engine
engine = create_engine(f"mysql+pymysql://{db_config['user']}:{db_config['password']}@{db_config['host']}/{db_config['database']}")

# Load saved model
with open('forest_model.pkl', 'rb') as file:
    model = pickle.load(file)

# Infinite loop, execute every 10 minutes
while True:
    # Connect to the database and fetch data
    query = """
    SELECT b.stockid, a.alertDate stockDate, 
           a.`maxPAR` s0maxPAR, a.`maxAmt` s0maxAmt, a.posAmtCnt s0pAmt, a.negAmtCnt s0nAmt, a.paRatePosCnt s0pAmt2,
           a.paRateNegCnt s0nAmt2, f.`maxPAR` s1maxPAR, f.`maxAmt` s1maxAmt, f.posAmtCnt s1pAmt, f.negAmtCnt s1nAmt,
           f.paRatePosCnt s1pAmt2, f.paRateNegCnt s1nAmt2,
           (a.`panVol50CntPos` * 3 + a.`panVol50CntNeg` - a.`panVol5CntPos` * 3 - a.`panVol5CntNeg`) S0zhujin,
           (f.`panVol50CntPos` * 3 + f.`panVol50CntNeg` - f.`panVol5CntPos` * 3 - f.`panVol5CntNeg`) S1zhujin , 
           PriceRate(b.OpenPriec, b.lastPrice) S0OenpRrice, PriceRate(g.OpenPriec, g.lastPrice) S1PriceRate , 
           g.accLastVolRate slop20, g.accBoolRate slop60, 
           PriceRate(g.HPrice - g.StockPrice , g.StockPrice) HRate, PriceRate(g.StockPrice - g.LPrice, g.StockPrice) LRate, 
           priceRate(g.StockPrice, g.MA5) guai5, priceRate(g.StockPrice, g.MA10) guai10 , g.kShadow, g.lastVolRate, g.avg5VolRate,
           RFR(b.instantRise,b.messRise,b.instantFall,b.messFall) s0RFR ,RFR(g.instantRise,g.messRise,g.instantFall,g.messFall) s1RFR 
            FROM `alertlist` a 
            INNER JOIN investBase b ON a.stockid = b.stockid AND a.alertDate = b.recDate  
            INNER JOIN alertList f ON f.stockid = a.stockid AND f.alertDate = b.lastDate 
            INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate 
            WHERE a.alertDate = CURRENT_DATE and priceRate(g.StockPrice, g.MA5) <= 3
            AND priceRate(g.StockPrice, g.MA10) <= 3
            AND g.StockDiffRate <= 1.5
            AND PriceRate(b.OpenPriec, b.lastPrice) >= 1
    """
    df = pd.read_sql(query, engine)

    # Ensure the data format is correct for model prediction
    X_test = df.drop(['stockid', 'stockDate'], axis=1)

    # Convert all columns to numeric
    X_test = X_test.apply(pd.to_numeric, errors='coerce')

    # Validate the data
    print("Columns in X_test:", X_test.columns)
    print("Data types in X_test:", X_test.dtypes)
    print("First few rows of X_test:", X_test.head())

    # Ensure the feature names match those used during training
    expected_features = ['s0maxPAR', 's0maxAmt', 's0pAmt', 's0nAmt', 's0pAmt2', 's0nAmt2', 's1maxPAR', 's1maxAmt', 's1pAmt', 's1nAmt', 's1pAmt2', 's1nAmt2', 'S0zhujin', 'S1zhujin', 'S0OenpRrice', 'S1PriceRate', 'slop20', 'slop60', 'HRate', 'LRate', 'guai5', 'guai10', 'kShadow', 'lastVolRate', 'avg5VolRate', 's0RFR', 's1RFR']  # Add all expected feature names here
    for feature in expected_features:
        if feature not in X_test.columns:
            X_test[feature] = 0  # Add missing feature with default value

    # Reorder columns to match the order used during training
    X_test = X_test[expected_features]

    # Fetch the best threshold from the database
    threshold_query = "SELECT `forestthreshold`,`xgthreshold`  FROM `ai_params` ORDER BY `stockDate` LIMIT 1;"
    best_threshold = pd.read_sql(threshold_query, engine).iloc[0, 0]
    #best_threshold = 0.29140249432353804  # This is the best threshold you found earlier
    # Make predictions
    predictions = model.predict_proba(X_test)[:, 1]
    df['forestPredict'] = (predictions >= best_threshold).astype(int)

    # Insert predictions into the database
    for index, row in df.iterrows():
        stock_date = row['stockDate']
        stock_id = row['stockid']
        forest_predict = row['forestPredict']
        
        # Construct SQL statement
        sql = text("""
            INSERT INTO `ai_predict` (`stockDate`, `StockID`, `forestPredict`) 
            VALUES (:stock_date, :stock_id, :forest_predict) 
            ON DUPLICATE KEY UPDATE `forestPredict` = :forest_predict;
        """)
        
        # Execute SQL statement
        with engine.connect() as connection:
            connection.execute(sql, {'stock_date': stock_date, 'stock_id': stock_id, 'forest_predict': forest_predict})

    # Wait for 10 minutes before the next iteration
    time.sleep(600)