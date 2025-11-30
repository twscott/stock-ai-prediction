import warnings
import pickle
import pymysql
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
from sklearn.model_selection import train_test_split, GridSearchCV
from imblearn.over_sampling import SMOTE
from sklearn.metrics import classification_report, confusion_matrix, precision_recall_curve
from sqlalchemy import create_engine, text
from xgboost import XGBClassifier
from collections import Counter
import sys
import json

# Settings
data_src = 's60'
period = '2d'
sav_path = ''
ai_save = 'xgb'
filename = f'{sav_path}xgboost_trade_ontime.sav'
random_seed = 123
command=''
# Database settings
db_settings = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "db": "sst",
    "charset": "utf8"
}

def fetch_sql(datatype='ai'):
    command = """
        SELECT b.stockDate AS PredictDate, a.transDate AS futureDate, a.stockid,
    """
    if datatype == 'ai2d':
        command += "IF(priceRate(a.HPrice, a.lastPrice) >= 9 , 1, 0) AS grade, "
    elif datatype == 'aiGdn':
        command += "IF(priceRate(a.HPrice, a.lastPrice) <= 1 , 1, 0) AS grade, " 
    elif datatype == 'aiGdn2':
        command += "IF(priceRate(a.HPrice, a.lastPrice) >= 9, 1, 0) AS grade, "         
    else : # ai, ai3d 
        command += "IF(priceRate(a.HPrice, a.lastPrice) >= 9, 1, 0) AS grade, "
    
    command += """
       
        IFNULL(b.forestPredict, 0) AS amt_forest,
        IFNULL(b.xgboostPredict, 0) AS amt_xg,
        IFNULL(b.fscore, 0) * IFNULL(b.forestPredict, 0) + IFNULL(c.xgscore, 0) * IFNULL(b.xgboostPredict, 0) AS amt_score,
        
        IFNULL(c.forestPredict, 0) AS pavr_forest,
        IFNULL(c.xgboostPredict, 0) AS pavr_xg,
        IFNULL(c.forestPredict, 0) * IFNULL(c.fscore, 0) + IFNULL(c.xgboostPredict, 0) * IFNULL(c.xgscore, 0) AS pavr_score,
        
        IFNULL(d.forestPredict, 0) AS zhu_forest,
        IFNULL(d.xgboostPredict, 0) AS zhu_xg,
        IFNULL(d.forestPredict, 0) * IFNULL(d.fscore, 0) + IFNULL(d.xgboostPredict, 0) * IFNULL(d.xgscore, 0) AS zhu_score,
        
        IFNULL(e.forestPredict, 0) AS bool_forest,
        IFNULL(e.xgboostPredict, 0) AS bool_xg,
        IFNULL(e.forestPredict, 0) * IFNULL(e.fscore, 0) + IFNULL(e.xgboostPredict, 0) * IFNULL(e.xgscore, 0) AS bool_score,
        
        IFNULL(f.forestPredict, 0) AS ivst_forest,
        IFNULL(f.xgboostPredict, 0) AS ivst_xg,
        IFNULL(f.forestPredict, 0) * IFNULL(f.fscore, 0) + IFNULL(f.xgboostPredict, 0) * IFNULL(f.xgscore, 0) AS ivst_score,
        
        IFNULL(i.forestPredict, 0) AS quan_forest,
        IFNULL(i.xgboostPredict, 0) AS quan_xg,
        IFNULL(i.forestPredict, 0) * IFNULL(i.fscore, 0) + IFNULL(i.xgboostPredict, 0) * IFNULL(i.xgscore, 0) AS quan_score,

        IFNULL(h.forestPredict, 0) AS apz_forest,
        IFNULL(h.xgboostPredict, 0) AS apz_xg,
        IFNULL(h.fscore, 0) * IFNULL(h.forestPredict, 0) + IFNULL(h.xgscore, 0) * IFNULL(h.xgboostPredict, 0) AS apz_score,        

        IFNULL(m.`forestPredict`, 0) AS rfr_forest, 
        IFNULL(m.`xgboostPredict`, 0) AS rfr_xg,
        IFNULL(m.`fscore`, 0) * IFNULL(m.`forestPredict`, 0) + IFNULL(m.`xgscore`, 0) * IFNULL(m.`xgboostPredict`, 0) AS rfr_score,
		
        IFNULL(k.forestPredict, 0) AS ych_forest, 
        IFNULL(k.xgboostPredict, 0) AS ych_xg,
        IFNULL(k.fscore, 0) * IFNULL(k.forestPredict, 0) + IFNULL(k.xgscore, 0) * IFNULL(k.xgboostPredict, 0) AS ych_score,
    
    """
    
    # if datatype in ['aiGdn', 'aiGdn2']:
    if datatype == 'aiGdn' or datatype == 'aiGdn2':
        command += """
        IFNULL(j.forestPredict, 0) AS gdn_forest,
        IFNULL(j.xgboostPredict, 0) AS gdn_xg,
        IFNULL(j.forestPredict, 0) * IFNULL(j.fscore, 0) + IFNULL(j.xgboostPredict, 0) * IFNULL(j.xgscore, 0) AS gdn_score,
        """
    
    command += """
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
    """
    
    command += """
        FROM tradedata a
        LEFT JOIN ai_predict b ON a.lastDate = b.stockDate AND b.StockID = a.StockID 
        AND b.dataType = 'amt'
    """
    
    if datatype == 'ai2d':
        command += "AND b.xgboostPredict + b.forestPredict > 0.6 "
    
    command += """
        LEFT JOIN ai_predict c ON a.lastDate = c.stockDate AND c.StockID = a.StockID AND c.dataType = 'pavr'
    """
    
    if datatype == 'ai2d':
        command += "AND c.xgboostPredict + c.forestPredict > 0.6 "
    
    command += """
        LEFT JOIN ai_predict d ON a.lastDate = d.stockDate AND d.StockID = a.StockID AND d.dataType = 'zhu'
    """
    
    if datatype == 'ai2d':
        command += "AND d.xgboostPredict + d.forestPredict > 0.6  "
    
    command += """
        LEFT JOIN ai_predict e ON a.lastDate = e.stockDate AND e.StockID = a.StockID AND e.dataType = 'bool'
    """
    
    if datatype == 'ai2d':
        command += "AND e.xgboostPredict  + e.forestPredict > 0.6  "
    
    command += """
        LEFT JOIN ai_predict f ON a.lastDate = f.stockDate AND f.StockID = a.StockID AND f.dataType = 'ivst'
    """
    
    if datatype == 'ai2d':
        command += "AND f.xgboostPredict > 0.6 + f.forestPredict > 0.6  "
    
    command += """
        LEFT JOIN ai_predict i ON a.lastDate = i.stockDate AND i.StockID = a.StockID AND i.dataType = 'quan'
    """
    
    if datatype == 'ai2d':
        command += "AND i.xgboostPredict >  + i.forestPredict > 0.6  "

    command += """
        Left JOIN alertList g ON g.alertDate = a.lastDate AND g.StockID = a.StockID 
    """
    command += """
        LEFT JOIN ai_predict h ON a.lastDate = h.stockDate AND h.StockID = a.StockID AND h.dataType = 'apz'
    """

    command += """
        LEFT JOIN ai_predict m ON a.lastDate = m.stockDate AND m.StockID = a.StockID AND m.dataType = 'RFR'
    """
    if datatype == 'ai2d':
        command += "AND h.xgboostPredict + h.forestPredict > 0.6 "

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
        IFNULL(k.forestPredict, 0) + IFNULL(k.xgboostPredict, 0)) > 0  
        """

    elif datatype != 'ai3d':
        command += """
        WHERE 
        (IFNULL(b.forestPredict, 0) + IFNULL(b.xgboostPredict, 0) + IFNULL(d.forestPredict, 0) + IFNULL(d.xgboostPredict, 0) +
        IFNULL(e.forestPredict, 0) + IFNULL(e.xgboostPredict, 0) + IFNULL(f.forestPredict, 0) + IFNULL(f.xgboostPredict, 0) +
        IFNULL(c.forestPredict, 0) + IFNULL(c.xgboostPredict, 0) + IFNULL(i.forestPredict, 0) + IFNULL(i.xgboostPredict, 0)
        + IFNULL(h.forestPredict, 0) + IFNULL(h.xgboostPredict, 0) + IFNULL(k.forestPredict, 0) + IFNULL(k.xgboostPredict, 0) ) > 0  
        """
    else:
        command += """
        WHERE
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
    if datatype == 'ai4d':
        command += """ AND z.stockDiffRate >= 4 """ 
    elif datatype == 'aiL5': 
        command += """ AND z.stockDiffRate <= 5 """ 
    return command


# Establish MySQL connection
def get_sql_connection():
    try:
        conn = pymysql.connect(**db_settings)
        return conn
    except Exception as ex:
        print(ex)

# Create SQLAlchemy engine
engine = create_engine(f"mysql+pymysql://{db_settings['user']}:{db_settings['password']}@{db_settings['host']}/{db_settings['db']}")

# Fetch data from the database
# Fetch data from the database
def get_from_db(command):
    df = pd.read_sql(command, engine)
    filename = f'{sav_path}{ai_save}_{data_src}_{period}.sav'
    return df, filename


def preprocess_data(df):
    # 根據日期升序排序資料
    df = df.sort_values(by='PredictDate')
    
    # 處理遺漏值，只對數值列進行填充操作
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].median())
    
    return df

def split_data(df, train_ratio=0.8):
    # 計算訓練資料的數量
    train_size = int(len(df) * train_ratio)
    
    # 分割資料集
    train_df = df.iloc[:train_size]
    test_df = df.iloc[train_size:]
    
    # 移除不需要的欄位
    train_df = train_df.drop(columns=['PredictDate', 'futureDate', 'stockid'])
    test_df = test_df.drop(columns=['PredictDate', 'futureDate', 'stockid'])
    
    # 分離特徵和標籤
    X_train = train_df.drop(columns=['grade'])
    y_train = train_df['grade']
    X_test = test_df.drop(columns=['grade'])
    y_test = test_df['grade']
    
    return X_train, X_test, y_train, y_test


from imblearn.over_sampling import SMOTE

# Balance the dataset using SMOTE
def balance_dataset(X_train, y_train, random_seed=42):
    n_samples = len(X_train)
    if n_samples < 2:
        # If there are fewer than 2 samples, return the original data
        return X_train, y_train
    
    # Ensure n_neighbors is less than or equal to the number of samples in the minority class
    n_neighbors = min(5, n_samples - 1)
    smote = SMOTE(k_neighbors=n_neighbors, random_state=random_seed)
    try:
        X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)
    except ValueError as e:
        print(f"SMOTE error: {e}")
        return X_train, y_train
    
    return X_train_balanced, y_train_balanced


def train_model(X_train_balanced, y_train_balanced):
    param_grid = {
        'n_estimators': [100, 200, 300],  # 保持原範圍
        'max_depth': [3, 6],              # 適度減少範圍
        'learning_rate': [0.01, 0.1, 0.3],# 保持原範圍
        'subsample': [0.8, 1.0],          # 適度減少範圍
        'colsample_bytree': [0.8, 1.0],   # 適度減少範圍
        'scale_pos_weight': [1, 10, 100]  # 保持原範圍
    }

    xgb = XGBClassifier(random_state=42, eval_metric='logloss')
    grid_search = GridSearchCV(estimator=xgb, param_grid=param_grid, scoring='f1', cv=4, verbose=1, n_jobs=-1)  # 適度減少 cv 到 4
    grid_search.fit(X_train_balanced, y_train_balanced)

    print("Best parameters found:", grid_search.best_params_)
    print("Best F1 score:", grid_search.best_score_)
    return grid_search.best_estimator_


# Evaluate the model and determine the best threshold
def evaluate_model(model, X_test, y_test):
    y_prob_test = model.predict_proba(X_test)[:, 1]
    precision, recall, thresholds = precision_recall_curve(y_test, y_prob_test)
    best_f1, best_threshold = 0, 0

    for threshold in thresholds:
        y_pred_test = (y_prob_test >= threshold).astype(int)
        report = classification_report(y_test, y_pred_test, zero_division=0, output_dict=True)
        f1 = report['1']['f1-score']
        if f1 > best_f1:
            best_f1, best_threshold = f1, threshold

    print(f"Best threshold: {best_threshold}, Best F1-Score: {best_f1}")

    y_pred_adjusted = (y_prob_test >= best_threshold).astype(int)
    conf_matrix_adjusted = confusion_matrix(y_test, y_pred_adjusted)
    
    print("Confusion Matrix with best threshold:")
    print(conf_matrix_adjusted)
    print("Classification Report with best threshold:")
    print(classification_report(y_test, y_pred_adjusted))

    # Convert confusion matrix to JSON format
    conf_matrix_json = json.dumps(conf_matrix_adjusted.tolist())
    print("Confusion Matrix in JSON format:")
    print(conf_matrix_json)

    return best_threshold, conf_matrix_json


# Save the model
def save_model(model, filename):
    with open(filename, 'wb') as file:
        pickle.dump(model, file)



def insert_results_to_db(conf_matrix, best_threshold, command, datatype):
    # Ensure conf_matrix is a NumPy array
    if not isinstance(conf_matrix, np.ndarray):
        conf_matrix = np.array(conf_matrix)
    
    # Convert the confusion matrix to a string with the desired format
    conf_matrix_str = str(conf_matrix.tolist())

    sql_insert = text("""
        INSERT INTO `ai_params` (`stockDate`, `xgMatrix`, `xgthreshold`, `sqlstr`, `datatype`) 
        VALUES (CURRENT_DATE, :conf_matrix_str, :best_threshold, :sql_str, :datatype) 
        ON DUPLICATE KEY UPDATE `xgMatrix` = :conf_matrix_str, `xgthreshold` = :best_threshold, `sqlstr` = :sql_str, `datatype` = :datatype;
    """)
    
    with engine.connect() as connection:
        connection.execute(sql_insert, {
            'conf_matrix_str': conf_matrix_str,
            'best_threshold': best_threshold,
            'sql_str': command,
            'datatype': datatype
        })

# Display feature importance
def display_feature_importance(model, feature_names):
    importances = model.feature_importances_
    indices = np.argsort(importances)[::-1]
    for i in range(len(feature_names)):
        print(f"{feature_names[indices[i]]}: {importances[indices[i]]}")

# Remove low importance features
def remove_low_importance_features(model, X_train_balanced, threshold=0.01):
    importances = model.feature_importances_
    low_importance_features = [feature for feature, importance in zip(X_train_balanced.columns, importances) if importance < threshold]
    X_train_reduced = X_train_balanced.drop(columns=low_importance_features)
    return X_train_reduced, low_importance_features

# 主函數
# trainType = a : dppan >= 1.2
# trainType = b : dppan < 1.2 and dppan >= 0.8
# trainType = c : dppan < 0.8
# Example usage in main function
def main(datatype, ifShowFeature):
    ex_dataType = datatype
    print(f'\n\n*****  processing train/ xgboost/{ex_dataType} \n\n')

    command = fetch_sql(datatype)
    df_all, filename = get_from_db(command)
    if df_all.empty:
        print(f'\n\n**************ai_xgboostTrain  {datatype} No data retrieved from the database. \n\n')
        return
    
    df_all = preprocess_data(df_all)
    X_train, X_test, y_train, y_test = split_data(df_all)
    
    # Balance the dataset
    X_train_balanced, y_train_balanced = balance_dataset(X_train, y_train)

    # Train the model
    model = train_model(X_train_balanced, y_train_balanced)

    if ifShowFeature:
        # Display feature importance
        feature_names = X_train.columns
        display_feature_importance(model, feature_names)
        
        # Remove low importance features and retrain the model
        X_train_reduced, low_importance_features = remove_low_importance_features(model, X_train_balanced)
        X_test_reduced = X_test.drop(columns=low_importance_features)
        model_reduced = train_model(X_train_reduced, y_train_balanced)
        best_threshold, conf_matrix_adjusted = evaluate_model(model_reduced, X_test_reduced, y_test)
    else:
        best_threshold, conf_matrix_adjusted = evaluate_model(model, X_test, y_test)

    # Save the model
    save_model(model, f'.\{sav_path}{ex_dataType}_xgboost_model.pkl')

    # Insert results into the database
    insert_results_to_db(conf_matrix_adjusted, best_threshold, command, ex_dataType)

if __name__ == "__main__":
    main('aiYch', 0) 
    main('aiL5', 0) 
    main('ai', 0) #ai, ai3d 次日 > 6
    main('ai2d', 0) #次2日 加總 > 12
    main('ai3d', 0) #ai3d 次日 > 6 
    main('ai4d', 0) #當日 > 4 而  次日 > 6
    main('aiGdn', 0) #次日 < -1
    main('aiGdn2', 0) #次日 > 2
    