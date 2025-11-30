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

def fetch_sql(datatype='amt',  trainType='a'):
    command = """
        SELECT b.transDate PredictDate, c.transDate futureDate, b.stockid, """ 
    if(datatype == 'gdn' or datatype == 'gdn2'):
        command = command + """ if(c.StockDiffRate <=-1, 1, 0) grade, """
    else:
        command = command + """ if(c.StockDiffRate >=6, 1, 0) grade, """
        
    command = command + """ 
        a.`maxPAR` maxPAR, a.`maxAmt` maxAmt, a.posAmtCnt - a.negAmtCnt amtDiff, 		
        a.paRatePosCnt - a.paRateNegCnt zhuDiff,
        (a.`panVol50CntPos` * 3 + a.`panVol5CntPos` - a.`panVol50CntNeg` * 3 - a.`panVol5CntNeg`) S0zhujin,
		# b.stockDiffRate as StockDiffRate, 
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
		
        #`crossedLines`(`b`.`StockPrice`,`b`.`lastPrice`,`b`.`MA5`,`b`.`MA10`,`b`.`MA20`) bCrossedLines,
        `crossedLines`(`g`.`StockPrice`,`g`.`lastPrice`,`g`.`MA5`,`g`.`MA10`,`g`.`MA20`) gCrossedLines,
        `crossedLines`(`h`.`StockPrice`,`h`.`lastPrice`,`h`.`MA5`,`h`.`MA10`,`h`.`MA20`) hCrossedLines,
		
        g.`EndShadow5` gEndShadow5 , h.`EndShadow5` hEndShadow5,

        if(g.MACDNote > '' or h.MACDNote > '', 1, 0) MACDNote, 

        b.jumpKong bjumpKong, g.jumpKong gjumpKong,  h.jumpKong hjumpKong , 
        case b.StockType when '上市' then (`TSEUP`/(`TSEUP`+`TSEDN`)) 
        when '上櫃' then (`OTCUP`/(`OTCUP`+`OTCDN`)) 
        when '興櫃' then (`XINUP`/(`XINUP`+`XINDN`)) 
        else 0.5 end dapanrate
        
        # a 今天， b 今天  c 明天（預測日）， g 昨天， h 前天
         FROM tradeData b 
         left join `alertlist` a on a.`alertDate` = b.TransDate and a.stockid = b.stockid 
         inner join tradeData c on c.lastDate = b.transDate and a.stockid = c.stockid 
         INNER JOIN tradeData g ON g.stockid = a.stockid AND g.TransDate = b.lastDate
         INNER JOIN tradeData h ON h.stockid = a.stockid AND h.TransDate = g.lastDate
		 inner join dapan x on x.dapanDate = b.transDate """
    if(trainType == 'a'): 
            command = command + """ and (`TSEUP`+`OTCUP`)/(`TSEDN`+`OTCDN`) >= 1.2 """
    elif(trainType == 'b'):
            command = command + """ and (`TSEUP`+`OTCUP`)/(`TSEDN`+`OTCDN`) < 1.2 
            and (`TSEUP`+`OTCUP`)/(`TSEDN`+`OTCDN`) >= 0.8 """
    elif(trainType == 'c'):
            command = command + """ and (`TSEUP`+`OTCUP`)/(`TSEDN`+`OTCDN`) < 0.8 """
    
    if datatype == 'ych': #昨天被選中
         command += """  INNER JOIN 
         (SELECT distinct a.stockid, a.stockDate FROM `ai_predict` a 
          where a.`dataType` in ('aiL5', 'ai', 'ai2d', 'ai3d', 'ai4d', 'aiGdn2', 'ai5d', 'ai6d', 'aiontime', 'aiontime2', 'aiontimeYch') 
          and (xgboostPredict >= 0.9 or forestPredict >= 0.9 or (xgboostPredict+forestPredict) > 1.7 )) q 
          on q.stockid = a.stockid and q.stockDate = b.lastDate """

    elif (datatype == 'apz'):
        command = command + """  where 
            (a.maxAmt >= 3 or maxPAR > 30 or a.`panVol50CntPos` * 3 + a.`panVol5CntPos` >=5 ) and (a.posAmtCnt  - a.negAmtCnt >= 1) 
            and PriceRate(g.StockPrice, g.MA5) <= 6 and (a.pApRatePosCnt - pApRateNegCnt) >= 1     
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
def get_from_db(command):
    conn = get_sql_connection()
    df = pd.read_sql(command, conn)
    filename = f'{sav_path}{ai_save}_{data_src}_{period}.sav'
    return df, filename



# 資料預處理函數
# 資料預處理函數
def preprocess_data(df, train_ratio=0.8):
    # 根據日期升序排序資料
    df = df.sort_values(by='PredictDate')
    
    # 處理遺漏值，只對數值列進行填充操作
    numeric_cols = df.select_dtypes(include=[np.number]).columns
    df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].median())
    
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

# Balance the dataset using SMOTE
def balance_dataset(X_train, y_train):
    n_neighbors = min(5, len(X_train) - 1)
    smote = SMOTE(k_neighbors=n_neighbors, random_state=random_seed)
    X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)
    return X_train_balanced, y_train_balanced

    
#     return grid_search.best_estimator_
def train_model(X_train_balanced, y_train_balanced):
    param_grid = {
        'n_estimators': [100, 200, 300],
        'max_depth': [3, 6],
        'learning_rate': [0.01, 0.1, 0.3],
        'subsample': [0.8, 1.0],
        'colsample_bytree': [0.8, 1.0],
        'scale_pos_weight': [1, 10, 100]
    }

    xgb = XGBClassifier(random_state=42, eval_metric='logloss')
    grid_search = GridSearchCV(estimator=xgb, param_grid=param_grid, scoring='f1', cv=5, verbose=1, n_jobs=-1)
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

# Insert results into the database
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
def main(datatype, ifShowFeature, trainType = 'a'):
    ex_dataType = datatype + '_' + trainType
    print(f'\n\n*****  processing train/ xgboost/{ex_dataType} \n\n')

    if datatype == 'end':
        command = fetch_end_sql(datatype, trainType)
    else:
        command = fetch_sql(datatype, trainType)   
    df_all, filename = get_from_db(command)
    if df_all.empty:
        print(f'\n\n************** xgboostTraining  {datatype} No data retrieved from the database. \n\n')
        return
    
    X_train, X_test, y_train, y_test = preprocess_data(df_all)
    
    # Check if y_train has more than one class
    if len(np.unique(y_train)) <= 1:
        print(f"Skipping training for {ex_dataType} due to only one class in y_train.")
        return
    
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
    main('RFR', 0, 'a')
    main('RFR', 0, 'b')
    main('RFR', 0, 'c')

    main('apz', 0, 'a')
    main('apz', 0, 'b')
    main('apz', 0, 'c')

    main('ivst', 0, 'd')    
    main('quan', 0, 'd')
    main('bool', 0, 'd')
    main('ych', 0, 'd')
    
    main('amt', 0, 'a')
    main('amt', 0, 'b')
    main('amt', 0, 'c')
        
    main('zhu', 0, 'a')
    main('zhu', 0, 'b')
    main('zhu', 0, 'c')                  
    
   
    main('pavr', 0, 'a')        
    main('pavr', 0, 'b')        
    main('pavr', 0, 'c')        

    main('xin', 0, 'a')  
    main('xin', 0, 'c')  
    main('xin', 0, 'b')  


    main('gdn', 0, 'a')
    main('gdn', 0, 'b')
    main('gdn', 0, 'c')