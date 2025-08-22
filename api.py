import sqlite3
import pandas as pd
import os
import re
from typing import Dict, List, Optional, Tuple, Any
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # 解决跨域问题

# ---------------------- 配置常量 ----------------------
TABLE_NAME = "herbal_info"
DB_PATH = "herbal_database.db"
EXCEL_PATH = "张丹-藏羌彝走廊常用药材数据库.xlsx"

# 字段映射关系
FIELD_MAPPING = {
    "excel_to_db": {
        "序号": "serial_number",
        "植物名": "plant_name",
        "拉丁名": "latin_name",
        "类": "category",
        "形态": "morphology",
        "科": "family",
        "药物名（羌）": "qiang_name",
        "功能主治": "qiang_function",
        "药物名（彝）": "yi_name",
        "功能主治.1": "yi_function",
        "药物名（藏）": "tibetan_name",
        "功能主治.2": "tibetan_function",
        "海拔（最低）": "min_altitude",
        "海拔（最高）": "max_altitude",
        "海拔": "altitude_range",
        "分布": "distribution"
    },
    "db_to_display": {
        "serial_number": "序号",
        "plant_name": "植物名",
        "latin_name": "拉丁名",
        "category": "类",
        "morphology": "形态",
        "family": "科",
        "qiang_name": "羌族名称",
        "qiang_function": "羌族功能主治",
        "yi_name": "彝族名称",
        "yi_function": "彝族功能主治",
        "tibetan_name": "藏族名称",
        "tibetan_function": "藏族功能主治",
        "min_altitude": "最低海拔",
        "max_altitude": "最高海拔",
        "altitude_range": "海拔范围",
        "distribution": "分布区域"
    }
}

# 民族相关字段组
ETHNIC_FIELDS = {
    "藏族": {"name": "tibetan_name", "function": "tibetan_function"},
    "羌族": {"name": "qiang_name", "function": "qiang_function"},
    "彝族": {"name": "yi_name", "function": "yi_function"}
}

# 所有功能主治字段
ALL_FUNCTION_FIELDS = ["羌族功能主治", "彝族功能主治", "藏族功能主治"]

# 比较时需要排除的字段
EXCLUDE_COMPARE_FIELDS = ["序号", "id"]

# 症状同义词映射（新增头晕相关同义词）
SYMPTOM_SYNONYMS = {
    "头晕": ["头晕", "头昏", "眩晕", "头眩", "头重脚轻", "眩晕症", "头昏沉"],  # 新增头晕同义词
    "感冒": ["感冒", "伤风", "着凉", "流感", "时疫感冒", "风寒感冒", "风热感冒", "外感风寒", "感冒发热", "疫疠感冒"],
    "发烧": ["发烧", "发热", "高热", "低热", "寒热往来", "午后潮热", "骨蒸劳热", "瘟病发热", "热病发烧"],
    "胃痛": ["胃痛", "胃脘痛", "胃病", "胃寒痛", "胃热痛", "胃脘胀痛", "心口痛", "胃痞痛", "食积胃痛"],
    "咳嗽": ["咳嗽", "咳喘", "干咳", "痰咳", "肺热咳嗽", "肺寒咳嗽", "久咳", "咳嗽带血", "百日咳", "顿咳"],
    "消炎": ["消炎", "抗炎", "消肿", "清热解毒", "疮疡肿毒", "痈肿", "疔疮", "热毒", "疮疖"],
    "止痛": ["止痛", "镇痛", "疼痛", "剧痛", "隐痛", "酸痛", "刺痛", "神经痛", "痹痛", "跌打痛"],
    "关节炎": ["关节炎", "关节痛", "关节肿胀", "风湿痹痛", "风寒湿痹", "筋骨疼痛", "痹症", "关节积黄水"],
    "腹泻": ["腹泻", "泄泻", "痢疾", "水泻", "溏泻", "久泻", "湿热泻痢", "寒泻", "食积腹泻"],
    "便秘": ["便秘", "大便秘结", "肠燥便秘", "习惯性便秘", "产后便秘"],
    "黄疸": ["黄疸", "身目发黄", "肝胆湿热", "湿热黄疸", "阳黄", "阴黄"],
    "头痛": ["头痛", "头风痛", "偏头痛", "巅顶痛", "风热头痛", "风寒头痛", "肝热头痛"],
    "水肿": ["水肿", "浮肿", "腹水", "四肢肿胀", "肾性水肿", "心性水肿", "黄水病", "水臌"],
    "跌打损伤": ["跌打损伤", "跌打瘀痛", "扭伤", "挫伤", "骨折", "跌打肿痛", "瘀血作痛"],
    "皮肤病": ["皮肤病", "湿疹", "癣", "疥癣", "疮疡", "皮肤瘙痒", "黄水疮", "麻风病", "风疹"],
    "惊风": ["惊风", "小儿惊风", "急惊风", "慢惊风", "惊厥", "抽搐", "痉挛"],
    "月经不调": ["月经不调", "经闭", "痛经", "经血过多", "崩漏", "带下", "产后恶露"],
    "肺炎": ["肺炎", "肺热", "肺部疾病", "肺痈", "咳喘", "痰热壅肺", "肺脓疡"],
    "肝炎": ["肝炎", "肝热", "肝胆湿热", "黄疸型肝炎", "肝中毒", "肝病"],
}

# ---------------------- 数据库连接管理 ----------------------
def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_database():
    """初始化数据库"""
    if not os.path.exists(DB_PATH) or os.path.getsize(DB_PATH) == 0:
        print("数据库不存在或为空，开始初始化...")
        conn = get_db_connection()
        create_table(conn)
        if os.path.exists(EXCEL_PATH):
            import_from_excel(EXCEL_PATH, conn)
        else:
            print(f"警告：未找到Excel文件 {EXCEL_PATH}，数据库可能为空")
        conn.close()

# ---------------------- 数据库基础操作 ----------------------
def create_table(conn: sqlite3.Connection) -> None:
    cursor = conn.cursor()
    create_table_sql = f"""
    CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        serial_number INTEGER,
        plant_name TEXT NOT NULL,
        latin_name TEXT,
        category TEXT,
        morphology TEXT,
        family TEXT,
        qiang_name TEXT,
        qiang_function TEXT,
        yi_name TEXT,
        yi_function TEXT,
        tibetan_name TEXT,
        tibetan_function TEXT,
        min_altitude TEXT,
        max_altitude TEXT,
        altitude_range TEXT,
        distribution TEXT
    )
    """
    try:
        cursor.execute(create_table_sql)
        conn.commit()
        print(f"表 {TABLE_NAME} 创建/验证成功")
    except Exception as e:
        print(f"创建表失败: {str(e)}")
        conn.rollback()
        raise

def import_from_excel(excel_path: str, db_conn: sqlite3.Connection) -> Tuple[int, int]:
    if not os.path.exists(excel_path):
        raise FileNotFoundError(f"Excel文件不存在: {excel_path}")

    try:
        excel_file = pd.ExcelFile(excel_path)
        sheet_name = excel_file.sheet_names[0]
        df = excel_file.parse(sheet_name)
        df = df.dropna(axis=1, how='all')

        db_columns = FIELD_MAPPING["excel_to_db"]
        valid_columns = [col for col in df.columns if col in db_columns]
        df = df[valid_columns].rename(columns=db_columns)

        cursor = db_conn.cursor()
        cursor.execute(f"DELETE FROM {TABLE_NAME}")

        columns_str = ", ".join(df.columns)
        placeholders = ", ".join(["?"] * len(df.columns))
        insert_sql = f"INSERT INTO {TABLE_NAME} ({columns_str}) VALUES ({placeholders})"

        success_count = 0
        fail_count = 0

        for index, row in df.iterrows():
            try:
                row_data = [None if pd.isna(value) else value for value in row.tolist()]
                cursor.execute(insert_sql, row_data)
                success_count += 1
            except Exception as e:
                fail_count += 1
                print(f"第 {index + 1} 条数据导入失败: {str(e)}")

        db_conn.commit()
        print(f"数据导入完成 - 成功: {success_count} 条, 失败: {fail_count} 条")
        return success_count, fail_count

    except Exception as e:
        db_conn.rollback()
        print(f"导入数据时发生错误: {str(e)}")
        raise

# ---------------------- 基础查询功能 ----------------------
def get_all_plant_names(conn: sqlite3.Connection) -> List[str]:
    try:
        cursor = conn.cursor()
        cursor.execute(f"SELECT DISTINCT plant_name FROM {TABLE_NAME} ORDER BY plant_name")
        results = cursor.fetchall()
        return [row[0] for row in results if row[0]]
    except Exception as e:
        print(f"获取植物名称列表失败: {str(e)}")
        return []

def get_plant_info(conn: sqlite3.Connection, plant_name: str) -> Optional[Dict[str, Any]]:
    try:
        cursor = conn.cursor()
        cursor.execute(f"SELECT * FROM {TABLE_NAME} WHERE plant_name = ?", (plant_name,))
        row = cursor.fetchone()

        if not row:
            return None

        columns = [desc[0] for desc in cursor.description]
        result = {}
        for col, value in zip(columns, row):
            display_name = FIELD_MAPPING["db_to_display"].get(col, col)
            result[display_name] = value if value is not None else "无记录"

        return result
    except Exception as e:
        print(f"查询植物信息失败: {str(e)}")
        return None

def query_plant_details(conn: sqlite3.Connection, plant_name: str,
                       target_fields: Optional[List[str]] = None) -> Dict[str, Any]:
    plant_info = get_plant_info(conn, plant_name)
    if not plant_info:
        return {"error": f"未找到植物“{plant_name}”的信息"}

    all_fields = list(plant_info.keys())

    if not target_fields or "all" in [f.lower() for f in target_fields]:
        return {
            "status": "success",
            "plant_name": plant_name,
            "data": plant_info
        }

    result_data = {}
    invalid_fields = []

    for field in target_fields:
        matched = False
        for info_field in all_fields:
            if field in info_field or info_field in field:
                result_data[info_field] = plant_info[info_field]
                matched = True
                break

        if not matched:
            invalid_fields.append(field)

    if invalid_fields:
        return {
            "status": "partial",
            "plant_name": plant_name,
            "data": result_data,
            "message": f"以下字段未找到: {', '.join(invalid_fields)}",
            "available_fields": all_fields
        }

    return {
        "status": "success",
        "plant_name": plant_name,
        "data": result_data
    }

def query_by_function(conn: sqlite3.Connection, symptoms: List[str],
                     logic: str = "or", specified_ethnic: Optional[str] = None) -> Dict[str, List[str]]:
    if not symptoms:
        return {"error": "未指定查询症状"}

    try:
        result = {
            "藏族": [],
            "羌族": [],
            "彝族": []
        }

        cursor = conn.cursor()
        ethnic_groups = [specified_ethnic] if specified_ethnic and specified_ethnic in ETHNIC_FIELDS else ETHNIC_FIELDS.keys()

        for ethnic in ethnic_groups:
            func_field = FIELD_MAPPING["db_to_display"][ETHNIC_FIELDS[ethnic]["function"]]
            db_func_field = ETHNIC_FIELDS[ethnic]["function"]
            conditions = []
            params = []
            for symptom in symptoms:
                conditions.append(f"{db_func_field} LIKE ?")
                params.append(f"%{symptom}%")

            if logic.lower() == "and":
                where_clause = " AND ".join(conditions)
            else:
                where_clause = " OR ".join(conditions)

            query_sql = f"SELECT DISTINCT plant_name FROM {TABLE_NAME} WHERE {where_clause}"
            cursor.execute(query_sql, params)
            plants = [row[0] for row in cursor.fetchall() if row[0]]
            result[ethnic] = plants

        return result

    except Exception as e:
        print(f"功效查询失败: {str(e)}")
        return {"error": str(e)}

# ---------------------- 比较分析功能 ----------------------
def compare_plants(conn: sqlite3.Connection, plant_names: List[str]) -> Dict[str, Any]:
    plant_infos = {}
    for plant in plant_names:
        info = get_plant_info(conn, plant)
        if not info:
            return {"error": f"未找到植物“{plant}”的信息"}
        plant_infos[plant] = info

    all_fields = [f for f in list(plant_infos[plant_names[0]].keys()) if f not in EXCLUDE_COMPARE_FIELDS]
    differences = {}

    for field in all_fields:
        values = []
        for info in plant_infos.values():
            value = str(info.get(field, "无记录")).strip() or "无记录"
            values.append(value)

        if len(set(values)) > 1:
            differences[field] = {
                plant: plant_infos[plant].get(field, "无记录")
                for plant in plant_names
            }

    return {
        "status": "success",
        "plants": plant_names,
        "differences": differences,
        "count": len(differences)
    }

def find_common_features(conn: sqlite3.Connection, plant_names: List[str]) -> Dict[str, Any]:
    if len(plant_names) < 2:
        return {"error": "至少需要两种植物才能查找共同点"}

    plant_infos = {}
    for plant in plant_names:
        info = get_plant_info(conn, plant)
        if not info:
            return {"error": f"未找到植物“{plant}”的信息"}
        plant_infos[plant] = info

    common_fields = set([f for f in plant_infos[plant_names[0]].keys() if f not in EXCLUDE_COMPARE_FIELDS])
    for plant in plant_names[1:]:
        common_fields.intersection_update([f for f in plant_infos[plant].keys() if f not in EXCLUDE_COMPARE_FIELDS])

    common_features = {}
    for field in common_fields:
        values = []
        for info in plant_infos.values():
            value = str(info.get(field, "无记录")).strip() or "无记录"
            values.append(value)

        if len(set(values)) == 1 and values[0] not in ["无记录", ""]:
            common_features[field] = values[0]

    return {
        "status": "success",
        "plants": plant_names,
        "common_features": common_features,
        "count": len(common_features)
    }

def compare_similarities_and_differences(conn: sqlite3.Connection, plant_names: List[str]) -> Dict[str, Any]:
    common = find_common_features(conn, plant_names)
    if "error" in common:
        return common

    diff = compare_plants(conn, plant_names)
    if "error" in diff:
        return diff

    return {
        "status": "success",
        "plants": plant_names,
        "common_features": common["common_features"],
        "differences": diff["differences"],
        "common_count": common["count"],
        "difference_count": diff["count"]
    }

# ---------------------- 自然语言解析功能（核心优化部分） ----------------------
def parse_query(question: str, all_plants: List[str]) -> Dict[str, Any]:
    question = question.strip()
    if not question:
        return {"error": "请输入查询内容"}

    # 标准化问题：去除标点、转为小写
    normalized = re.sub(r'[^\w\s]', '', question).lower()
    
    # 提取植物名称
    plant_names = []
    for plant in all_plants:
        if plant.lower() in normalized or re.search(rf"\b{re.escape(plant.lower())}\b", normalized):
            plant_names.append(plant)
    
    # 去重并优先保留长名称
    plant_names = list(sorted(set(plant_names), key=lambda x: len(x), reverse=True))
    
    # 1. 处理功效查询（优先判断）
    function_keywords = ["功效", "功能", "主治", "作用"]
    if any(kw in normalized for kw in function_keywords) and plant_names:
        target_plant = plant_names[0]
        
        # 识别特定民族
        specified_ethnic = None
        ethnic_triggers = {
            "藏族": ["藏族的", "藏医的", "藏药的"],
            "羌族": ["羌族的", "羌医的", "羌药的"],
            "彝族": ["彝族的", "彝医的", "彝药的"]
        }
        
        for ethnic, triggers in ethnic_triggers.items():
            if any(trig in normalized for trig in triggers):
                specified_ethnic = ethnic
                break
        
        # 特定民族功效查询
        if specified_ethnic:
            return {
                "intent": "plant_details",
                "params": {
                    "plant": target_plant,
                    "fields": [f"{specified_ethnic}功能主治"]
                }
            }
        # 通用功效查询
        else:
            return {
                "intent": "plant_details",
                "params": {
                    "plant": target_plant,
                    "fields": ALL_FUNCTION_FIELDS
                }
            }
    
    # 2. 处理比较类查询
    if len(plant_names) >= 2:
        if any(word in normalized for word in ["区别", "不同", "差异"]):
            return {
                "intent": "compare",
                "params": {"plants": plant_names}
            }
        elif any(word in normalized for word in ["共同点", "相同", "共同"]):
            return {
                "intent": "common",
                "params": {"plants": plant_names}
            }
        elif any(word in normalized for word in ["异同", "相同和不同", "相同与不同"]):
            return {
                "intent": "similarity_and_difference",
                "params": {"plants": plant_names}
            }
    
    # 3. 处理单植物非功效查询
    if plant_names:
        target_plant = plant_names[0]
        target_fields = []

        # 识别其他字段查询
        field_patterns = [
            (r"拉丁名|拉丁名称", "拉丁名"),
            (r"类|类别", "类"),
            (r"科|科目", "科"),
            (r"形态|形态特征", "形态"),
            (r"海拔|生长海拔", ["最低海拔", "最高海拔", "海拔范围"]),
            (r"最高海拔", "最高海拔"),
            (r"最低海拔", "最低海拔"),
            (r"藏医名称|藏族名称|藏名", "藏族名称"),
            (r"羌医名称|羌族名称|羌名", "羌族名称"),
            (r"彝医名称|彝族名称|彝名", "彝族名称"),
            (r"分布|产地|生长地", "分布区域")
        ]

        # 检查是否查询所有信息
        if any(word in normalized for word in ["所有", "全部", "详细", "完整"]):
            return {
                "intent": "plant_details",
                "params": {"plant": target_plant, "fields": ["all"]}
            }

        # 匹配具体字段
        for pattern, fields in field_patterns:
            if re.search(pattern, normalized):
                if isinstance(fields, list):
                    target_fields.extend(fields)
                else:
                    target_fields.append(fields)

        target_fields = list(set(target_fields))

        return {
            "intent": "plant_details",
            "params": {
                "plant": target_plant,
                "fields": target_fields if target_fields else ["all"]
            }
        }
    
    # 4. 处理症状功效查询（治疗/缓解/推荐XX的药材）- 核心优化
    # 增强触发词：加入"推荐"，确保"推荐"类句式被识别
    symptom_triggers = ["治", "疗", "功效", "功能", "主治", "缓解", "治疗", "推荐"]
    if any(word in normalized for word in symptom_triggers):
        # 预处理：过滤冗余词，避免"药材""推荐"干扰症状提取
        redundant_words = ["药材", "药", "推荐", "的", "有哪些", "什么", "哪些"]
        for word in redundant_words:
            normalized = normalized.replace(word, "")
        
        # 提取症状
        symptoms = []
        # 优先匹配同义词表
        for symptom, synonyms in SYMPTOM_SYNONYMS.items():
            for syn in synonyms:
                if syn in normalized:
                    symptoms.append(symptom)
                    break  # 每个症状只匹配一次
        
        # 兜底：从"缓解/治疗/推荐"后提取症状
        if not symptoms:
            match = re.search(r"(缓解|治疗|推荐)(.*)", normalized)
            if match and match.group(2).strip():
                symptoms.append(match.group(2).strip())

        if symptoms:
            # 识别特定民族
            specified_ethnic = None
            for ethnic in ETHNIC_FIELDS.keys():
                if ethnic in normalized:
                    specified_ethnic = ethnic
                    break

            # 识别逻辑关系（和/且表示同时满足）
            logic = "and" if "和" in normalized or "且" in normalized else "or"
            return {
                "intent": "function_query",
                "params": {
                    "symptoms": symptoms, 
                    "logic": logic,
                    "specified_ethnic": specified_ethnic
                }
            }
    
    # 无法识别的查询
    return {
        "error": "未能理解您的查询，请尝试：\n"
                "- 查询植物信息：如“羌活的功能主治”“黄蜀葵的详细信息”\n"
                "- 比较植物：如“羌活和当归的区别”“黄蜀葵与箭叶秋葵的共同点”\n"
                "- 功效查询：如“治疗感冒的药材”“胃痛该如何缓解”“推荐缓解头晕的药材”"
    }

# ---------------------- Flask 接口定义 ----------------------
@app.route('/parse_query', methods=['POST'])
def api_parse_query():
    """解析自然语言查询，返回查询意图和参数"""
    try:
        data = request.json
        question = data.get('question', '')
        conn = get_db_connection()
        all_plants = get_all_plant_names(conn)
        result = parse_query(question, all_plants)
        conn.close()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"解析查询失败：{str(e)}"})

@app.route('/plant_details', methods=['GET'])
def api_plant_details():
    """查询植物详情"""
    try:
        plant = request.args.get('plant', '')
        fields = request.args.get('fields', '').split(',')
        if not plant:
            return jsonify({"error": "请指定植物名称"})
        
        conn = get_db_connection()
        result = query_plant_details(conn, plant, fields)
        conn.close()
        return jsonify(result.get('data', result))
    except Exception as e:
        return jsonify({"error": f"查询植物详情失败：{str(e)}"})

@app.route('/compare_plants', methods=['GET'])
def api_compare_plants():
    """比较植物区别"""
    try:
        plants = request.args.get('plants', '').split(',')
        if len(plants) < 2:
            return jsonify({"error": "至少需要两种植物进行比较"})
        
        conn = get_db_connection()
        result = compare_plants(conn, plants)
        conn.close()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"比较植物失败：{str(e)}"})

@app.route('/common_features', methods=['GET'])
def api_common_features():
    """查询植物共同点"""
    try:
        plants = request.args.get('plants', '').split(',')
        if len(plants) < 2:
            return jsonify({"error": "至少需要两种植物查找共同点"})
        
        conn = get_db_connection()
        result = find_common_features(conn, plants)
        conn.close()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"查询共同点失败：{str(e)}"})

@app.route('/similarity_and_difference', methods=['GET'])
def api_similarity_and_difference():
    """查询植物异同点"""
    try:
        plants = request.args.get('plants', '').split(',')
        if len(plants) < 2:
            return jsonify({"error": "至少需要两种植物进行异同分析"})
        
        conn = get_db_connection()
        result = compare_similarities_and_differences(conn, plants)
        conn.close()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"分析异同点失败：{str(e)}"})

@app.route('/function_query', methods=['POST'])
def api_function_query():
    """查询治疗特定症状的药材"""
    try:
        data = request.json
        symptoms = data.get('symptoms', [])
        logic = data.get('logic', 'or')
        specified_ethnic = data.get('specified_ethnic')
        
        if not symptoms:
            return jsonify({"error": "请指定查询的症状"})
        
        conn = get_db_connection()
        result = query_by_function(conn, symptoms, logic, specified_ethnic)
        conn.close()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": f"查询功效药材失败：{str(e)}"})

# ---------------------- 启动应用 ----------------------
if __name__ == '__main__':
    init_database()
    app.run(host='0.0.0.0', port=5000)