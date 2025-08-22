// 配置后端 API 地址（与 Flask 服务保持一致）
const API_BASE_URL = "http://localhost:5000"; 

// 字段映射（数据库字段 → 前端显示名称）
const FIELD_MAPPING = {
    "藏族名称": "藏族名称",
    "羌族名称": "羌族名称",
    "彝族名称": "彝族名称",
    "拉丁名": "拉丁名",
    "类": "类",
    "科": "科",
    "形态": "形态",
    "最低海拔": "最低海拔",
    "最高海拔": "最高海拔",
    "海拔范围": "海拔范围",
    "分布区域": "分布区域",
    "羌族功能主治": "羌族功能主治",
    "彝族功能主治": "彝族功能主治",
    "藏族功能主治": "藏族功能主治"
};

// 页面加载完成后初始化
document.addEventListener("DOMContentLoaded", () => {
    const searchBtn = document.getElementById("searchBtn");
    const queryInput = document.getElementById("queryInput");
    const resultContainer = document.getElementById("resultContainer");

    // 点击查询按钮触发查询
    searchBtn.addEventListener("click", () => {
        handleQuery(queryInput, resultContainer);
    });

    // 按Enter键触发查询
    queryInput.addEventListener("keypress", (event) => {
        if (event.key === "Enter") {
            handleQuery(queryInput, resultContainer);
        }
    });

    // 支持输入框获取焦点时按ESC清空内容
    queryInput.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            queryInput.value = "";
        }
    });
});

/**
 * 处理查询逻辑的核心函数
 * @param {HTMLInputElement} input - 查询输入框元素
 * @param {HTMLDivElement} container - 结果展示容器
 */
function handleQuery(input, container) {
    const question = input.value.trim();
    
    // 验证输入不为空
    if (!question) {
        alert("请输入查询内容（例如：羌活的生长海拔、羌活和当归的区别）");
        input.focus(); // 聚焦回输入框
        return;
    }
    
    // 显示加载状态
    container.innerHTML = `
        <div class="loading">
            <div class="spinner"></div>
            <p>查询中，请稍候...</p>
        </div>
    `;

    // 发送查询请求到后端
    fetch(`${API_BASE_URL}/parse_query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question })
    })
    .then(res => {
        // 处理HTTP错误状态
        if (!res.ok) {
            throw new Error(`服务器错误：${res.status}`);
        }
        return res.json();
    })
    .then(data => {
        container.innerHTML = ""; // 清空加载状态
        renderResult(data, container);
    })
    .catch(err => {
        // 显示错误信息
        container.innerHTML = `
            <div class="error">
                <p>❌ 查询失败：${err.message}</p>
                <p>请检查服务是否启动或网络连接</p>
            </div>
        `;
    });
}
/**
 * 根据查询意图渲染不同结果
 * @param {Object} data - 后端返回的查询结果
 * @param {HTMLDivElement} container - 结果展示容器
 */
function renderResult(data, container) {
    if (data.error) {
        container.innerHTML = `<div class="error">${data.error}</div>`;
        return;
    }

    const intent = data.intent;
    const params = data.params;

    // 清空可能存在的其他结果区域
    container.innerHTML = "";

    switch (intent) {
        case "plant_details":
            renderPlantDetails(params, container);
            break;
        case "compare":
            renderComparison(params, container);
            break;
        case "common":
            renderCommonFeatures(params, container);
            break;
        case "similarity_and_difference":
            renderSimilaritiesAndDifferences(params, container);
            break;
        case "function_query":
            renderFunctionQuery(params, container);
            break;
        default:
            container.innerHTML = `<div class="error">无法识别的查询意图，请尝试其他问题</div>`;
    }
}

/**
 * 渲染植物详情（精准显示查询字段）
 * @param {Object} params - 包含植物名和查询字段的参数
 * @param {HTMLDivElement} container - 结果展示容器
 */
function renderPlantDetails(params, container) {
    const { plant, fields } = params;
    fetch(`${API_BASE_URL}/plant_details?plant=${encodeURIComponent(plant)}&fields=${fields.join(',')}`)
    .then(res => res.json())
    .then(data => {
        if (data.error) {
            container.innerHTML = `<div class="error">${data.error}</div>`;
            return;
        }

        // 定义基础信息的展示顺序
        const basicOrder = [
            { key: "藏族名称", title: "藏族名称" },
            { key: "羌族名称", title: "羌族名称" },
            { key: "彝族名称", title: "彝族名称" },
            { key: "拉丁名", title: "拉丁名" },
            { key: "类", title: "类" },
            { key: "科", title: "科" },
            { key: "形态", title: "形态" },
            { key: "最低海拔", title: "最低海拔" },
            { key: "最高海拔", title: "最高海拔" },
            { key: "海拔范围", title: "海拔范围" },
            { key: "分布区域", title: "分布区域" }
        ];

        // 功能主治字段
        const functionFields = ["羌族功能主治", "彝族功能主治", "藏族功能主治"];
        
        // 过滤出需要显示的字段
        const displayFields = Object.keys(data).filter(key => FIELD_MAPPING[key]);
        
        let html = `<div class="card">
            <h2>${plant} 详情</h2>
            <div class="details-grid">`;

        // 判断是否只查询了特定字段
        const isSpecificField = fields.length === 1 && fields[0] !== "all";
        
        // 按自定义顺序渲染基础信息（只显示查询的字段）
        const hasBasicInfo = basicOrder.some(item => displayFields.includes(item.key));
        if (hasBasicInfo) {
            html += `<div class="info-section">
                <h3>${isSpecificField ? '查询结果' : '基础信息'}</h3>
                <div class="detail-list">`;

            basicOrder.forEach(({ key, title }) => {
                if (displayFields.includes(key)) {
                    const value = data[key] || "无记录";
                    html += `<div class="detail-item"><strong>${title}：</strong>${value}</div>`;
                }
            });

            html += `</div></div>`;
        }

        // 单独处理功能主治（只显示查询的字段）
        const hasFunctionInfo = functionFields.some(field => displayFields.includes(field));
        if (hasFunctionInfo) {
            html += `<div class="info-section">
                <h3>民族医药功能</h3>
                <div class="detail-list">`;
            functionFields.forEach(field => {
                if (displayFields.includes(field)) {
                    html += `<div class="detail-item"><strong>${field}：</strong>${data[field]}</div>`;
                }
            });
            html += `</div></div>`;
        }

        html += `</div></div>`;
        container.innerHTML = html;
    })
    .catch(err => {
        container.innerHTML = `<div class="error">查询植物详情失败：${err.message}</div>`;
    });
}

/**
 * 渲染植物对比结果
 * @param {Object} params - 包含植物列表的参数
 * @param {HTMLDivElement} container - 结果展示容器
 */
// 修改对比植物差异的渲染函数
function renderComparison(params, container) {
    const { plants } = params;
    fetch(`${API_BASE_URL}/compare_plants?plants=${plants.map(p => encodeURIComponent(p)).join(',')}`)
    .then(res => res.json())
    .then(data => {
        if (data.error) {
            container.innerHTML = `<div class="error">${data.error}</div>`;
            return;
        }

        // 定义差异点的显示顺序
        const fieldOrder = [
            "类", 
            "科", 
            "形态", 
            "最低海拔", 
            "最高海拔", 
            "海拔范围",
            "藏族名称",
            "羌族名称",
            "彝族名称",
            "拉丁名",
            "藏族功能主治",
            "羌族功能主治",
            "彝族功能主治",
            "分布区域"
        ];

        // 按指定顺序排序差异点
        const orderedDifferences = {};
        // 先添加指定顺序的字段
        fieldOrder.forEach(field => {
            if (data.differences[field]) {
                orderedDifferences[field] = data.differences[field];
            }
        });
        // 添加剩余未在指定顺序中的字段（如果有）
        Object.keys(data.differences).forEach(field => {
            if (!fieldOrder.includes(field) && !orderedDifferences[field]) {
                orderedDifferences[field] = data.differences[field];
            }
        });

        let html = `<div class="card">
            <h2>${plants.join(" 与 ")} 的区别对比</h2>
        `;
        
        if (Object.keys(orderedDifferences).length === 0) {
            html += `<p class="no-result">未发现明显区别</p>`;
        } else {
            html += `<div class="comparison-grid">`;
            for (const [field, values] of Object.entries(orderedDifferences)) {
                html += `<div class="comparison-item">
                    <h3>${field}</h3>
                    <div class="comparison-values">`;
                for (const [plant, value] of Object.entries(values)) {
                    html += `<p><strong>${plant}：</strong>${value}</p>`;
                }
                html += `</div></div>`;
            }
            html += `</div>`;
        }
        
        html += `</div>`;
        container.innerHTML = html;
    })
    .catch(err => {
        container.innerHTML = `<div class="error">对比植物失败：${err.message}</div>`;
    });
}

// 修改异同分析中差异点的渲染函数
function renderSimilaritiesAndDifferences(params, container) {
    const { plants } = params;
    fetch(`${API_BASE_URL}/similarity_and_difference?plants=${plants.map(p => encodeURIComponent(p)).join(',')}`)
    .then(res => res.json())
    .then(data => {
        if (data.error) {
            container.innerHTML = `<div class="error">${data.error}</div>`;
            return;
        }

        // 定义差异点的显示顺序
        const fieldOrder = [
            "类", 
            "科", 
            "形态", 
            "最低海拔", 
            "最高海拔", 
            "海拔范围",
            "藏族名称",
            "羌族名称",
            "彝族名称",
            "拉丁名",
            "藏族功能主治",
            "羌族功能主治",
            "彝族功能主治",
            "分布区域"
        ];

        // 按指定顺序排序差异点
        const orderedDifferences = {};
        fieldOrder.forEach(field => {
            if (data.differences[field]) {
                orderedDifferences[field] = data.differences[field];
            }
        });
        Object.keys(data.differences).forEach(field => {
            if (!fieldOrder.includes(field) && !orderedDifferences[field]) {
                orderedDifferences[field] = data.differences[field];
            }
        });

        let html = `<div class="card">
            <h2>${plants.join(" 的异同分析")}</h2>
            
            <div class="similarity-section">
                <h3>共同点</h3>
        `;
        
        if (Object.keys(data.common_features).length === 0) {
            html += `<p class="no-result">未发现明显共同点</p>`;
        } else {
            html += `<ul class="common-list">`;
            for (const [field, value] of Object.entries(data.common_features)) {
                html += `<li><strong>${field}：</strong>${value}</li>`;
            }
            html += `</ul>`;
        }
        
        html += `</div><div class="difference-section"><h3>区别</h3>`;
        
        if (Object.keys(orderedDifferences).length === 0) {
            html += `<p class="no-result">未发现明显区别</p>`;
        } else {
            html += `<div class="comparison-grid">`;
            for (const [field, values] of Object.entries(orderedDifferences)) {
                html += `<div class="comparison-item">
                    <h4>${field}</h4>
                    <div class="comparison-values">`;
                for (const [plant, value] of Object.entries(values)) {
                    html += `<p><strong>${plant}：</strong>${value}</p>`;
                }
                html += `</div></div>`;
            }
            html += `</div>`;
        }
        
        html += `</div></div>`;
        container.innerHTML = html;
    })
    .catch(err => {
        container.innerHTML = `<div class="error">分析异同点失败：${err.message}</div>`;
    });
}


/**
 * 渲染植物共同点
 * @param {Object} params - 包含植物列表的参数
 * @param {HTMLDivElement} container - 结果展示容器
 */
function renderCommonFeatures(params, container) {
    const { plants } = params;
    fetch(`${API_BASE_URL}/common_features?plants=${plants.map(p => encodeURIComponent(p)).join(',')}`)
    .then(res => res.json())
    .then(data => {
        if (data.error) {
            container.innerHTML = `<div class="error">${data.error}</div>`;
            return;
        }

        let html = `<div class="card">
            <h2>${plants.join(" 与 ")} 的共同点</h2>
        `;
        
        if (Object.keys(data.common_features).length === 0) {
            html += `<p class="no-result">未发现明显共同点</p>`;
        } else {
            html += `<ul class="common-list">`;
            for (const [field, value] of Object.entries(data.common_features)) {
                html += `<li><strong>${field}：</strong>${value}</li>`;
            }
            html += `</ul>`;
        }
        
        html += `</div>`;
        container.innerHTML = html;
    })
    .catch(err => {
        container.innerHTML = `<div class="error">查询共同点失败：${err.message}</div>`;
    });
}
/**
 * 渲染功效查询结果（使用顿号分隔药材名称）
 * @param {Object} params - 包含症状和民族筛选的参数
 * @param {HTMLDivElement} container - 结果展示容器
 */
function renderFunctionQuery(params, container) {
    const { symptoms, logic, specified_ethnic } = params;
    fetch(`${API_BASE_URL}/function_query`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ symptoms, logic, specified_ethnic })
    })
    .then(res => res.json())
    .then(data => {
        if (data.error) {
            container.innerHTML = `<div class="error">${data.error}</div>`;
            return;
        }

        let html = `<div class="card">
            <h2>针对“${symptoms.join("、")}”的药材推荐</h2>
        `;
        
        let hasData = false;
        for (const [ethnic, plants] of Object.entries(data)) {
            if (plants.length > 0) {
                hasData = true;
                html += `<div class="ethnic-section">
                    <h3>${ethnic}医药推荐</h3>
                    <div class="plant-list">
                        ${plants.join('、')}
                    </div>
                </div>`;
            }
        }
        
        if (!hasData) {
            html += `<p class="no-result">未找到相关药材信息</p>`;
        }
        
        html += `</div>`;
        container.innerHTML = html;
    })
    .catch(err => {
        container.innerHTML = `<div class="error">查询功效药材失败：${err.message}</div>`;
    });
}
