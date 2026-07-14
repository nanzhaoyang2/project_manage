// 自动从 tasks.db 导出
window.REPORT_DATA = {
  "tasks": [
    {
      "id": 1,
      "task_no": "3258",
      "project": "CRM",
      "title": "YWE-CRM 增加一个字段",
      "description": "YWE-CRM 增加一个字段：揽收类型\n枚举\n前端为下拉列表：\n**司机揽收、清关行揽收**\n两个类型\n当【是否需要揽收】为是时，需要展示【揽收类型】字段。\n给账务中心使用，所以对应接口需要增加这个字段。\n客户查询接口：/api/customer/queryInfo 需要增加这个字段\n放在YWE-CRM给客服维护这个字段值，即客服可以在YWE-CRM编辑修改这个值。\n编辑修改接口也需要增加这个字段使得用户可以进行编辑修改",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 2,
      "task_no": "3588",
      "project": "CRM",
      "title": "【自助处理工单】添加取消自提状态",
      "description": "1.美国后台管理系统【自助处理工单】状态增加【取消自提】值。 当用户修改状态为【取消自提】时，向仓库发送请求。",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 3,
      "task_no": "3656",
      "project": "CRM",
      "title": "官网自取工单收件人短信格式支持优化",
      "description": "该功能为客户门户自助工单 发送短信验证码功能调整\n\n当是c. 前缀是+1的格式为 +1 xxx-xxx-xxxx格式的时候去除【+、-】空格等特殊符号在进行判断是否10位，非10位时需在前面+1进行验证；\n发送美国手机号验证码需带国际区号的11位数字；\n美国国际区号为1.最终发送验证需位带区号的纯数字，示例【15596769599】",
      "remark": "需要增加新表",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 4,
      "task_no": "3530",
      "project": "CRM",
      "title": "CRM【客户主体类型】字段修改及对应数据库初始化",
      "description": "1.在美国后台管理系统【客户管理】→【内部功能（技术）】→【CRM字典表】中字典编号和字典名称为【LLC】改成limited liability company。\n2.现已存在的【LLC】数据字段，需要修改为limited liability company。",
      "remark": "sql脚本执行",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 5,
      "task_no": "4103",
      "project": "CRM",
      "title": "YWE-CRM新增【账单邮箱】字段",
      "description": "YWE-CRM新增【账单邮箱】字段，用于给客户发送账单。\n\n在新增或编辑修改【账单邮箱】的时候需要用正则校验一下是否为邮箱格式。\n\n涉及到外部调用接口，需要加上对应字段。如ywe-crm 【客户信息查询】接口，内部修改数据接口也需要增加对应字段。",
      "remark": "需要增加sql：ALTER TABLE `cus_customer_info`    ADD COLUMN `billing_email` varchar(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci NULL DEFAULT NULL COMMENT '账单邮箱' AFTER `email`;\nINSERT INTO `sys_regex_rule` (`rule_code`, `rule_type`, `match_regex`, `extract_regex`, `description`, `status`,\n  `sort_order`)\n  VALUES ('EMAIL', 'EMAIL', '^[A-Z0-9._%+-]+@[A-Z0-9.-]+\\.[A-Z]{2,}$', NULL, '邮箱格式校验', 1, 1);",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 6,
      "task_no": "4101",
      "project": "CRM",
      "title": "YWE-CRM【客户状态】变更功能优化",
      "description": "在YWE-CRM中，客户状态从待审核到待签约状态的时候，给与客户活动状态默认值【冻结】，是否验证余额为【否】\n即只要生成客户号，客户活动状态赋予默认值【冻结】，是否验证余额为【否】。",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 7,
      "task_no": "4131",
      "project": "CRM",
      "title": "YWE-CRM调用ACC接口地址修改",
      "description": "",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 8,
      "task_no": "3845",
      "project": "CRM",
      "title": "官网创建自取工单自取地址显示优化",
      "description": "目前是以配送仓维度显示城市和邮编，需改为中心仓的城市和邮编的维度。\n即使是前置仓的包裹，在官网申请自取工单的时候，显示可以支持自取包裹模糊地址的维度也是中心仓的城市和邮编",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 9,
      "task_no": "3131",
      "project": "LMS",
      "title": "block.timeline.create针对BL03优化",
      "description": "",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 10,
      "task_no": "3217",
      "project": "LMS",
      "title": "express.order.sorting接口新增返参是否扫描单号为转单号",
      "description": "",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 11,
      "task_no": "3266",
      "project": "LMS",
      "title": "网格和分区表新增产品号字段，查询条件新增产品号字段查询",
      "description": "记得新增sql字段",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 12,
      "task_no": "3307",
      "project": "LMS",
      "title": "LMS系统配置页面新增功能模块【服务对应产品】【资源对应服务】",
      "description": "记得管理平台新增菜单、界面元素",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 13,
      "task_no": "3374",
      "project": "LMS",
      "title": "LMS登录接口优化",
      "description": "",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 14,
      "task_no": "3486",
      "project": "LMS",
      "title": "上下架清单新增字段上架时间和下架时间",
      "description": "记得新增sql字段",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 15,
      "task_no": "3650",
      "project": "LMS",
      "title": "PDA登录限制需求",
      "description": "需求详情： 1、LMS系统功能 路径：LMS系统-系统管理-PDA白名单配置 在PDA白名单配置的表中，新增字段：所属仓库。数据源为：LMS-档案管理-仓库管理中状态为“启用”的数据，同时在列表中进行展示，放在“创建人”前面。 进行“添加PDA白名单”操作时，增加该字段的展示，为下拉框选项。业务类型为“工号”时，非必填，业务类型为“设备号”、“通信MAC地址”时，必填。",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 16,
      "task_no": "3686",
      "project": "LMS",
      "title": "LMS-profile.groupName.list接口新增入参",
      "description": "LMS-profile.groupName.list接口新增入参判断查询配送仓的网格还是查询中心仓的网格，默认是查询中心仓的网格\n入参的话查询配送仓网格则根据入参查询网格表FDC的网格",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 17,
      "task_no": "3753",
      "project": "LMS",
      "title": "上下架清单页面优化以及重复下架提示",
      "description": "一、下架：\n如果已经操作过下架，重复操作下架时，给出报错提示；\n\n2、LMS-上下架清单页面：\n①、表头上面给出统计信息（示例如下）：\n总异常量：1200；有解决方案：500；已上架：900；已下架：100\n②、新增查询栏：最新解决方案；",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 18,
      "task_no": "3953",
      "project": "LMS",
      "title": "劳务LSC账号开通接口支持（labor.company.create）",
      "description": "labor.company.create接口优化调整，创建账号supplierCode和supplierAccount不再限制必填且存在",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-17 06:46:53"
    },
    {
      "id": 28,
      "task_no": "3947",
      "project": "LMS",
      "title": "LMS系统增加导出功能",
      "description": "增加导出功能的页面\n\n路由结果查询\n\n路由网格管理\n\n网格配置\n\n分区配置",
      "remark": "上线时窗口及元素增加权限",
      "status": 4,
      "created_at": "2026-06-18 06:16:21"
    },
    {
      "id": 29,
      "task_no": "4238",
      "project": "LMS",
      "title": "express.timeline.create针对EP09逻辑优化，判断当前运单非自营，节点有EP21的推送EP72，异常原因116",
      "description": "express.timeline.create针对EP09逻辑优化，判断当前运单非自营，节点有EP21的推送EP72，异常原因116\n\n上述逻辑优化为：\n\n判断非自营，且有EP21节点，且当前操作仓跟最新节点对应的仓库【订单表的】不一致则提交EP72节点，异常原因为116",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-18 06:52:20"
    },
    {
      "id": 30,
      "task_no": "3718",
      "project": "CRM",
      "title": "YWE-CRM客户签约流程线上化功能开发",
      "description": "- **1. YWE-CRM审核完客户，调用docusgin接口**\n  - ①【客户状态】从 待审核 到 待签约\n  - 接口url：http://localhost:5000/api/electronicSignature/sendTheEnvelope\n  - **必传字段：**\n    - /contractNo：合同编号\n    - /customer：客户名称\n    - /customerEntity：客户主体类型\n    - /customerAddress：客户公司地址（地址→城市 → 州 → 邮编 → 国家）\n    - /customerperson：业务联系人姓名\n    - /customerdetails：业务联系人电话\n    - /customerEmail：业务联系人邮箱\n    - /customerperson：销售姓名\n    - /payName：付款人姓名\n    - /accountNumber：付款人银行账号\n    - /bankName：银行名称\n    - /routingNumber：路由号\n    - /swiftCode：swift码\n    - /representative：签署人姓名\n    - /position：签署人职位\n    - /customerNumber：商户号\n    - /customerRegistered：用户登录手机号\n  - 传docusgin接口所需字段，给docusgin接口发起电子签到客户邮箱签约\n  - ②在YWE-CRM新增一个按钮【重推签约合同】，点击按钮调用docusgin接口\n  - ③在YWE-CRM新增一个按钮【取消推送合同】，点击按钮调用取消推送合同接口\n  - ④【客户状态】从 待审核 到 待签约 的时候。若客户为预付客户，则添加临时豁免额度=100美元，临时额度生效时间为今天，临时额度截止时间为今天+90天\n\n- **2. 开发接口给客户签约完成后调用**\n  - 接收客户签约状态：已完成签约、未完成签约\n  - 当接收到客户签约状态为已签约的时候，访问接口获取合同附件\n  - 接口：http://fat-sms-api-svc.fat-dds.svc.cluster.local/api/electronicSignature/getCompletedEnvelope\n  - 获取到的合同附件存在YWE-CRM【合同信息】中，存放字段：合同类型、合同编号、合同名称、合同附件、签约时间、状态\n  - 合同编号：\"[客户号]\"+ \"-\" + \"[签约日期]\" + \"-\" + \"[当天签约编号（比如说：01）]\"\n  - 合同名称：\"[公司名称]\" + \"合同\" + \"标准（或非标准）\" + \"_\" + \"预付（账期周结双周结月结）\"\n  - 合同附件：存放合同附件的地址\n  - 上传好合同信息后，将客户状态改为 已签约\n  - 存放好合同数据到我们服务器中\n  - 当客户状态为 已签约 的时候，【是否验证余额】字段改为 是",
      "remark": "- **接口文档**：https://console-docs.apipost.cn/preview/8990e246126568b3/ebbc4b723da1b393?target_id=2b2b85f4-a045-45d4-af99-227c449a7756\n- **密码**：462259",
      "status": 4,
      "created_at": "2026-06-22 09:32:17"
    },
    {
      "id": 31,
      "task_no": "4339",
      "project": "CRM",
      "title": "YWE-CRM新增【计费核算方式】和在【应收计费节点配置】加【产品编号】",
      "description": "1.YWE-CRM新增【计费核算方式】字段，用于给账务中心使用。\n\n计费核算方式：枚举值，存（取客户预报重，取YWE实际称量尺寸重量，取二者较大值）\n\n客户注册接口不需要添加。计费核算方式是客服维护，注册的时候不用填写；只需要在审核、更新、查询接口添加这个字段",
      "remark": "需要增加sql：ALTER TABLE cus_customer_info   ADD COLUMN calc_weight_method INT(11) DEFAULT NULL COMMENT   '计费核算方式：1=客户预报重，2=YWE实际称量尺寸重，3=取二者较大值'   AFTER customer_status;",
      "status": 4,
      "created_at": "2026-06-25 01:40:51"
    },
    {
      "id": 32,
      "task_no": "4390",
      "project": "LMS",
      "title": "LMS针对退件批次创建的自送类型业务也需要下发到OTS",
      "description": "LMS针对退件批次创建的自送类型业务也需要下发到OTS",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-25 06:25:39"
    },
    {
      "id": 33,
      "task_no": "4453",
      "project": "LMS",
      "title": "LMS-针对针对交货仓不符生成逻辑优化判断【EP61逻辑优化】",
      "description": "LMS-针对针对交货仓不符生成逻辑优化判断\n\n新增配置表：根据客户号来判断是否录入拦截。\n\n涉及接口调整：\n\nCT07提交EP61和sorting接口提交EP61",
      "remark": "需要增加新表:-- 创建入库仓校验配置表 CREATE TABLE IF NOT EXISTS `dds_inbound_check_configure` (     `id` BIGINT NOT NULL AUTO_INCREMENT,     `code` VARCHAR(255) NOT NULL COMMENT '客户号（orderSource）',     `status` INT NOT NULL DEFAULT 1 COMMENT '状态（1-启用，0-禁用）',     `create_by` VARCHAR(255) COMMENT '创建人',     `create_at` BIGINT COMMENT '创建时间（UTC 时间戳）',     `update_by` VARCHAR(255) COMMENT '修改人',     `update_at` BIGINT COMMENT '修改时间（UTC 时间戳）',     `deleted` BOOLEAN NOT NULL DEFAULT FALSE COMMENT '软删除标记',     PRIMARY KEY (`id`),     UNIQUE KEY `uk_code` (`code`) ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='入库仓校验配置表';",
      "status": 2,
      "created_at": "2026-06-29 07:24:45"
    },
    {
      "id": 34,
      "task_no": "4504",
      "project": "LMS",
      "title": "LMS-labor.company.create接口取消对supplierCode和supplierAccount唯一校验",
      "description": "labor.company.create接口取消对supplierCode和supplierAccount唯一校验",
      "remark": "",
      "status": 4,
      "created_at": "2026-06-29 10:15:56"
    },
    {
      "id": 36,
      "task_no": "4493",
      "project": "PSM",
      "title": "YWE-单号池服务维护管理开发",
      "description": "YWE-新增产品及服务管理系统-单号池模块\n\n详细文档详见附件：\n\n涉及功能模块及截图详见下方\n\n一、号段统计管理：\n\n二、创建单号池：\n\n三、上传单号池：\n\n四、批量生成YWE单号",
      "remark": "",
      "status": 2,
      "created_at": "2026-07-01 09:34:17"
    },
    {
      "id": 37,
      "task_no": "4544",
      "project": "LMS",
      "title": "DD SFTP推送 需将州转化为二字码推送",
      "description": "DD SFTP推送 需将州转化为二字码推送\n\n如图所示 需将框内转化为二字码\n\n将州字段转为二字码推送",
      "remark": "",
      "status": 2,
      "created_at": "2026-07-06 09:36:13"
    },
    {
      "id": 38,
      "task_no": "4530",
      "project": "LMS",
      "title": "DD下单重量取值更新",
      "description": "背景：由于YWE与DD的空运业务，YWE给DD是用客户打单的重量去传值，导致DD在机场称重的时候发现称重重量与YWE制单重量有差异，因此提高计费重量补运费差异\n\n需求：\n\n干线大包负重推送sftp服务的Manifest文件中的重量改为优先获取量体重量，没有量体重量改为获取客户下单重量",
      "remark": "",
      "status": 2,
      "created_at": "2026-07-06 10:06:41"
    },
    {
      "id": 39,
      "task_no": "4483",
      "project": "LMS",
      "title": "LMS-分箱创建转运任务时，件数赋值需要调整为按照当前分箱总件数均分在每个箱内",
      "description": "LMS-分箱创建转运任务时，件数赋值需要调整为按照当前分箱总件数均分在每个箱内",
      "remark": "",
      "status": 1,
      "created_at": "2026-07-09 03:32:54"
    },
    {
      "id": 40,
      "task_no": "4730",
      "project": "LMS",
      "title": "LMS订单详情页面新增分箱编号字段",
      "description": "LMS订单详情页面新增分箱编号字段",
      "remark": "",
      "status": 1,
      "created_at": "2026-07-10 02:32:49"
    }
  ],
  "weeks": [
    {
      "name": "南朝阳",
      "date": "2026-06-22",
      "content": "测试任务",
      "collaborator": ""
    },
    {
      "name": "南朝阳",
      "date": "2026-06-22",
      "content": "测试任务",
      "collaborator": ""
    },
    {
      "name": "南朝阳",
      "date": "2026-06-29",
      "content": "1. LMS针对退件批次创建的自送类型业务也需要下发到OTS调整\n2. YWE-CRM新增【计费核算方式】",
      "collaborator": ""
    },
    {
      "name": "南朝阳",
      "date": "2026-06-30",
      "content": "[4453] LMS-针对针对交货仓不符生成逻辑优化判断【EP61逻辑优化】",
      "collaborator": ""
    },
    {
      "name": "南朝阳",
      "date": "2026-07-01",
      "content": "1. LMS-针对针对交货仓不符生成逻辑优化判断【EP61逻辑优化】\n2. YWE-单号池服务需求澄清",
      "collaborator": ""
    },
    {
      "name": "南朝阳",
      "date": "2026-07-02",
      "content": "YWE-单号池服务维护管理开发",
      "collaborator": ""
    },
    {
      "name": "南朝阳",
      "date": "2026-07-03",
      "content": "YWE-单号池服务维护管理开发",
      "collaborator": ""
    },
    {
      "name": "南朝阳",
      "date": "2026-07-06",
      "content": "YWE-单号池服务维护管理导出、批量生成功能调整自测",
      "collaborator": ""
    },
    {
      "name": "南朝阳",
      "date": "2026-07-07",
      "content": "1. DD SFTP推送 需将州转化为二字码推送\n2. CRM自助工单增加日志记录",
      "collaborator": ""
    },
    {
      "name": "南朝阳",
      "date": "2026-07-08",
      "content": "1. DD下单重量取值更新\n2. 单号池需求变更调整",
      "collaborator": ""
    },
    {
      "name": "南朝阳",
      "date": "2026-07-09",
      "content": "1. CRM增加自助工单钉钉告警\n2. PSM部署测试环境",
      "collaborator": ""
    },
    {
      "name": "南朝阳",
      "date": "2026-07-10",
      "content": "1. LMS-分箱创建转运任务时，件数赋值需要调整为按照当前分箱总件数均分在每个箱内\n2. LMS订单详情页面新增分箱编号字段",
      "collaborator": ""
    }
  ],
  "meta": {
    "total": 30,
    "projects": [
      "CRM",
      "LMS",
      "PSM"
    ],
    "proj_cnt": {
      "CRM": 10,
      "LMS": 19,
      "PSM": 1
    },
    "status_cnt": {
      "4": 24,
      "2": 4,
      "1": 2
    },
    "status_map": {
      "1": "开发中",
      "2": "测试中",
      "3": "发布中",
      "4": "已发布"
    },
    "date_min": "2026-06-17",
    "date_max": "2026-07-10",
    "name": "南朝阳"
  }
};
