# 安裝 MySQL.Data 模組
Install-Package -Name MySql.Data -ProviderName NuGet -Scope CurrentUser

# 使用 C# 代碼執行 SQL 查詢
Add-Type -AssemblyName "MySql.Data"

$connStr = "Server=localhost;Database=sst;Uid=root;Pwd=;"
$conn = New-Object MySql.Data.MySqlClient.MySqlConnection($connStr)
$conn.Open()

$cmd = $conn.CreateCommand()
$cmd.CommandText = @"
SELECT COUNT(*) AS cnt 
FROM `ai_params` a 
INNER JOIN ( 
    SELECT MAX(lastupdate) AS maxlastupdate 
    FROM `ai_params`
) b 
ON SUBDATE(b.maxlastupdate, INTERVAL 30 MINUTE) < a.lastupdate;
"@

$cnt = $cmd.ExecuteScalar()
$conn.Close()

# Check if the query result is less than or equal to 20
if ($cnt -le 20) {
    # Change to the specified directory
    #Set-Location -Path "D:\scott_home\MyStock\pythonTool"
	Set-Location -Path "F:\scott_home\MyStock\pythonTool"
	
    # Run the Python scripts
    & python.exe .\forestTrain.py
    & python.exe .\xgboostTrain.py
    & python.exe .\ai_VS_predictByModel_0.py
    & python.exe .\ai_forestTrain.py
    & python.exe .\ai_xgboostTrain.py
    & python.exe .\ai2_VS_predictByModel_0.py
    & python.exe .\ai5d_forestTrain.py
    & python.exe .\ai5d_xgboostTrain.py
    & python.exe .\ai5_VS_predictByModel_0.py
} else {
    Write-Host "Condition not met. No actions performed."
}
