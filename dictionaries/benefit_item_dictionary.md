# 权益项字典

> 全部数据为虚构样例，不出现客户名称。计量单位与核销方式均为闭式枚举。

| 编码 | 名称 | 计量单位 | 核销方式 | 说明 |
|---|---|---|---|---|
| desk_month | 工位 | desk_month | booking_quota | 按月计的固定工位额度；unit=desk_month 时计量粒度=自然月 |
| meeting_room_hour | 会议室时长 | hour | booking_quota | 预订粒度 booking_granularity_minutes=60，按整小时核销 |
| event_seat | 活动名额 | seat | booking_quota | 按单场活动的席位名额核销 |
| course_seat | 学院课程名额 | course_seat | booking_quota | 按单门课程的上课名额核销 |
| matchmaking_session | 对接服务次数 | session | staff_assisted | 由运营人员协助完成对接后按次核销 |
| advisory_session | 咨询服务次数 | session | voucher_code | 凭权益券码预约咨询服务，按次核销 |
| brand_exposure | 品牌曝光 | session | self_service | 会员自主投放，按投放次数核销 |
| data_report | 数据报告 | report | self_service | 会员自主获取，按报告份数核销 |

## 闭式枚举定义

- 计量单位 `unit`：`seat | hour | session | desk_month | course_seat | report`
- 核销方式 `redemption_method`：`booking_quota | voucher_code | staff_assisted | self_service`

## 校验约定

- 档位字典引用的每个权益编码必须出现在本表，否则导出报 `missing_benefit_code`。
- `unit=hour` 的权益必须在说明中给出 `booking_granularity_minutes`，否则导出前拦截。
- 计量单位与核销方式不得为空。
