import warnings
import pickle
import pymysql
import pandas as pd
import numpy as np
from matplotlib import pyplot as plt
from sklearn.model_selection import train_test_split
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import RandomizedSearchCV
from sklearn.metrics import classification_report, roc_auc_score, roc_curve, confusion_matrix, precision_recall_curve
from sqlalchemy import create_engine, text
from collections import Counter
import sys
from scipy.stats import randint

# 設定隨機種子以保證實驗結果的可重現性
random_seed = 123
savPath = ''
ai_sav = 'frst'
dataSrc = 's60'
period = '2d'

# MySQL 連接設定
db_settings = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": "",
    "db": "sst",
    "charset": "utf8"
}

# Establish MySQL connection
def get_sql_connection():
    try:
        conn = pymysql.connect(**db_settings)
        return conn
    except Exception as ex:
        print(ex)

# 建立與 MySQL 的連接
# def get_sql_connection():
#     try:
#         # Create SQLAlchemy engine
#         engine = create_engine(f"mysql+pymysql://{db_settings['user']}:{db_settings['password']}@{db_settings['host']}/{db_settings['database']}")
#         # Get a connection from the engine
#         connection = engine.connect()
#         return connection
#     except Exception as ex:
#         print(ex)
#         return None

# 建立 SQLAlchemy 引擎
engine = create_engine(f"mysql+pymysql://{db_settings['user']}:{db_settings['password']}@{db_settings['host']}/{db_settings['db']}")

# 從資料庫中讀取資料
def get_from_db(command, start_date, end_date):
    conn = get_sql_connection()
    if conn is None:
        raise ConnectionError("Failed to connect to the database.")
    df = pd.read_sql(command, conn)
    return df

# 資料預處理函數
def preprocess_data(df):
    # 移除不需要的欄位
    df = df.drop(columns=['PredictDate', 'futureDate', 'stockid'])
    # 處理遺漏值
    df.fillna(df.median(), inplace=True)
    return df

# 資料分割函數
def split_data(df):
    X = df.drop(columns=['grade'])  # 特徵
    y = df['grade']  # 標籤
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    return X_train, X_test, y_train, y_test

# 資料平衡處理函數
from imblearn.over_sampling import SMOTE

def balance_data(X_train, y_train):
    # Calculate the minimum number of samples in any class
    class_counts = pd.Series(y_train).value_counts()
    min_class_samples = class_counts.min()

    # Set n_neighbors to a value that's safe for SMOTE
    n_neighbors = min(5, min_class_samples - 1)
    if n_neighbors < 1:
        raise ValueError("Not enough samples to apply SMOTE.")

    smote = SMOTE(k_neighbors=n_neighbors, random_state=42)
    X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)
    return X_train_balanced, y_train_balanced

# 訓練模型並進行參數調優
def train_model(X_train_balanced, y_train_balanced):
    param_dist = {
        'n_estimators': randint(100, 300),
        'max_depth': randint(3, 10),
        'min_samples_split': randint(2, 11),
        'min_samples_leaf': randint(1, 5),
        'bootstrap': [True, False]
    }
    # 設置類別權重
    rf = RandomForestClassifier(random_state=random_seed, class_weight={0: 0.1, 1: 0.9})
    random_search = RandomizedSearchCV(estimator=rf, param_distributions=param_dist, scoring='f1', cv=5, verbose=1, n_jobs=-1, n_iter=100, random_state=random_seed)
    random_search.fit(X_train_balanced, y_train_balanced)
    return random_search.best_estimator_

# 模型評估與閾值調整
def evaluate_model(model, X_test, y_test):
    y_prob_test = model.predict_proba(X_test)[:, 1]
    precision, recall, thresholds = precision_recall_curve(y_test, y_prob_test)
    best_f1 = 0
    best_threshold = 0
    for threshold in thresholds:
        y_pred_test = (y_prob_test >= threshold).astype(int)
        report = classification_report(y_test, y_pred_test, zero_division=0, output_dict=True)
        f1 = report['1']['f1-score']
        if f1 > best_f1:
            best_f1 = f1
            best_threshold = threshold
    return best_threshold, (y_prob_test >= best_threshold).astype(int)

# 保存模型
def save_model(model, filename):
    with open(filename, 'wb') as file:
        pickle.dump(model, file)

# 將結果插入資料庫
def insert_results_to_db(conf_matrix, best_threshold, sql_str, datatype):
    conf_matrix_str = str(conf_matrix.tolist())  # Convert confusion matrix to string
    sql = text("""
        INSERT INTO `ai_params` (`stockDate`, `forestMatrix`, `forestthreshold`, `sqlstr`, `datatype`)
        VALUES (CURRENT_DATE, :conf_matrix_str, :best_threshold, :sql_str, :datatype)
        ON DUPLICATE KEY UPDATE `forestMatrix` = :conf_matrix_str, `forestthreshold` = :best_threshold, `sqlstr` = :sql_str, `datatype` = :datatype;
    """)
    with engine.connect() as connection:
        connection.execute(sql, {
            'conf_matrix_str': conf_matrix_str,
            'best_threshold': best_threshold,
            'sql_str': sql_str,
            'datatype': datatype
        })

# 顯示特徵重要性
def display_feature_importance(model, feature_names):
    importances = model.feature_importances_
    indices = np.argsort(importances)[::-1]
    
    print("Feature ranking:")
    for f in range(len(feature_names)):
        print(f"{f + 1}. feature {feature_names[indices[f]]} ({importances[indices[f]]})")
    
    plt.figure()
    plt.title("Feature importances")
    plt.bar(range(len(feature_names)), importances[indices], align="center")
    plt.xticks(range(len(feature_names)), [feature_names[i] for i in indices], rotation=90)
    plt.xlim([-1, len(feature_names)])
    plt.show()

# 移除低重要性特徵
def remove_low_importance_features(model, X_train, threshold=0.001):
    importances = model.feature_importances_
    low_importance_features = [feature for feature, importance in zip(X_train.columns, importances) if importance < threshold]
    print(f"Removing low importance features: {low_importance_features}")
    X_train_reduced = X_train.drop(columns=low_importance_features)
    return X_train_reduced, low_importance_features

# 主函數
def main(datatype, ifShowFeature=0):
    print(f'\n\n*****  processing train/ forest/{datatype} \n\n')
    # if len(sys.argv) >= 2:
    #     datatype = sys.argv[1]
    #     ifShowFeature = int(sys.argv[2])

    # a 明天(預測日)， 其他:今天 b:amt, c:pavr, d:zhu, e:bool, f:ivst, i:quan
    command = """
    select a.stockDate PredictDate, z.transDate futureDate, a.stockid, if(z.StockDiffRate <=1, 1, 0) grade,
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
        case z.StockType when '上市' then (`TSEUP`/(`TSEUP`+`TSEDN`)) 
        when '上櫃' then (`OTCUP`/(`OTCUP`+`OTCDN`)) 
        when '興櫃' then (`XINUP`/(`XINUP`+`XINDN`)) 
        else 0.5 end dapanrate 

        
        # a 明天(預測日)， 其他:今天 b:amt, c:pavr, d:zhu, e:bool, f:ivst, i:quan, j:gdn 
        FROM ai_predict a 
        inner join tradedata z on a.stockId = z.stockid and a.stockDate=z.lastDate 
		
        LEFT JOIN `ai_predict` b ON a.stockDate = b.stockDate AND b.`StockID` = a.StockID 
        AND b.dataType = 'amt' 
        
        LEFT JOIN `ai_predict` c ON a.stockDate = c.stockDate AND c.`StockID` = a.StockID 
        AND c.dataType = 'pavr' 

        LEFT JOIN `ai_predict` d ON a.stockDate = d.stockDate AND d.`StockID` = a.StockID 
        AND d.dataType = 'zhu' 

        LEFT JOIN `ai_predict` e ON a.stockDate = e.stockDate AND e.`StockID` = a.StockID 
        AND e.dataType = 'bool' 

        LEFT JOIN `ai_predict` f ON a.stockDate = f.stockDate AND f.`StockID` = a.StockID 
        AND f.dataType = 'ivst' 

        LEFT JOIN `ai_predict` i ON a.stockDate = i.stockDate AND i.`StockID` = a.StockID 
        AND i.dataType = 'quan' 
		
		LEFT JOIN `ai_predict` j ON a.stockDate = j.stockDate AND j.`StockID` = a.StockID 
        AND j.dataType = 'gdn' 
		# and i.xgboostPredict > 20 
               
        inner join `alertList` g on g.alertDate = a.stockDate and g.`StockID` = a.StockID
        inner join dapan x on x.dapanDate = a.stockDate 
		where a.dataType like '%gdn%' 
		order by a.`stockDate`    
    """
    #and g.stockDiffRate <= 2.5 
    #and PriceRate(g.StockPrice, g.MA5) <= 10 
    df_all = get_from_db(command, '2022-7-1', '2022-12-6')
    df_all = preprocess_data(df_all)
    X_train, X_test, y_train, y_test = split_data(df_all)
    X_train_balanced, y_train_balanced = balance_data(X_train, y_train)
    model = train_model(X_train_balanced, y_train_balanced)
    
    if ifShowFeature:
        # 顯示特徵重要性
        feature_names = X_train.columns
        display_feature_importance(model, feature_names)
        
        # 移除低重要性特徵並重新訓練模型
        X_train_reduced, low_importance_features = remove_low_importance_features(model, X_train_balanced)
        X_test_reduced = X_test.drop(columns=low_importance_features)
        model_reduced = train_model(X_train_reduced, y_train_balanced)
        best_threshold, y_pred_adjusted = evaluate_model(model_reduced, X_test_reduced)
    else:
        best_threshold, y_pred_adjusted = evaluate_model(model, X_test, y_test)
    
    # 打印混淆矩陣
    conf_matrix_adjusted = confusion_matrix(y_test, y_pred_adjusted)
    print("Confusion Matrix with best threshold:")
    print(conf_matrix_adjusted)
    print("Classification Report with best threshold:")
    print(classification_report(y_test, y_pred_adjusted))

    # Save the appropriate model
    if ifShowFeature:
        save_model(model_reduced, f'.\{savPath}{datatype}_forest_model.pkl')
    else:
        save_model(model, f'.\{savPath}{datatype}_forest_model.pkl')

    insert_results_to_db(conf_matrix_adjusted, best_threshold, command, datatype)

if __name__ == "__main__":
    main('aiGdn', 0)