import pandas as pd
from sqlalchemy import create_engine
import re

def clean_altitude(value):
    """清洗海拔数据，提取数字部分"""
    if pd.isna(value):
        return None
    # 提取所有数字（支持范围如：2000-4000）
    numbers = re.findall(r'\d+', str(value))
    if numbers:
        return ''.join(numbers)  # 连接所有数字（如：2000-4000 → "20004000" 可后续拆分）
    return str(value)  # 如果没有数字，返回原始值

def process_herb_data(excel_file_path, db_config):
    try:
        # 1. 读取Excel数据
        print(f"正在读取Excel文件: {excel_file_path}")
        df = pd.read_excel(excel_file_path)
        
        # 2. 数据清洗和字段映射（适配中文表字段）
        print("正在处理数据...")
        
        # 重命名列名，映射到数据库中文字段名
        column_mapping = {
            "植物名": "植物名",  # Excel列名 → 数据库中文字段名
            "拉丁名": "拉丁名",
            "类": "类",
            "形态": "形态",
            "科": "科",
            "药物名（羌）": "药物名（羌）",
            "功能主治": "功能主治",
            "药物名（彝）": "药物名（彝）",
            "功能主治.1": "功能主治.1",
            "药物名（藏）": "药物名（藏）",
            "功能主治.2": "功能主治.2",
            "海拔（最低）": "海拔（最低）",
            "海拔（最高）": "海拔（最高）",
            "海拔": "海拔",
            "分布": "分布"
        }
        
        # 重命名列（确保Excel列名与映射完全一致）
        df = df.rename(columns=column_mapping)
        
        # 清洗海拔相关字段（适配中文表字段名）
        altitude_fields = ["海拔（最低）", "海拔（最高）"]
        for field in altitude_fields:
            if field in df.columns:
                df[field] = df[field].apply(clean_altitude)
        
        # 处理功能索引字段（如果需要，可扩展为中文名称）
        # 示例：若要截取“功能主治”前300字，可改为：
        # func_cols = ["功能主治", "功能主治.1", "功能主治.2"]
        # for col in func_cols:
        #     if col in df.columns:
        #         df[col + "_idx"] = df[col].apply(lambda x: x[:300] if len(x) > 300 else x)
        
        # 3. 连接数据库并导入数据
        print("正在连接数据库并导入数据...")
        # 创建数据库连接
        engine = create_engine(
            f"mysql+pymysql://{db_config['user']}:{db_config['password']}@"
            f"{db_config['host']}:{db_config['port']}/{db_config['database']}?charset=utf8mb4"
        )
        
        # 导入数据
        df.to_sql(
            name="herbs",
            con=engine,
            if_exists="replace",  
            index=False,
            chunksize=100  # 批量导入，适合大数据量
        )
        
        print(f"数据导入成功！共导入 {len(df)} 条记录")
        return True
        
    except Exception as e:
        print(f"导入过程中发生错误: {str(e)}")
        return False

if __name__ == "__main__":
    # 配置信息
    EXCEL_FILE_PATH = "E:\\Vsccodeproject\\3\\张丹-藏羌彝走廊常用药材数据库.xlsx"  # 替换为你的Excel文件路径
    
    DB_CONFIG = {
        "host": "localhost",
        "port": 3306,
        "user": "root",
        "password": "",  # 如果有密码，请填写
        "database": "藏羌彝医药查询"
    }
    
    # 执行数据导入
    process_herb_data(EXCEL_FILE_PATH, DB_CONFIG)