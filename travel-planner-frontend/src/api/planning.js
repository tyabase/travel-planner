import request from './index';

/**
 * 创建旅行规划
 * @param {Object} data - 规划数据
 * @param {string} data.cityId - 城市ID
 * @param {string} data.startDate - 出发日期
 * @param {number} data.days - 旅行天数
 * @param {number} data.budget - 每日预算
 * @param {string} data.style - 旅行风格
 * @param {Array} data.interests - 兴趣标签
 * @param {Object} data.companions - 同行人信息
 * @returns {Promise} 规划结果
 */
export function createPlanning(data) {
  return request.post('/api/planning/create', data);
}

/**
 * 重新优化规划
 * @param {string|number} planId - 规划ID
 * @param {Object} data - 优化参数
 * @returns {Promise} 优化后的规划结果
 */
export function reoptimizePlanning(planId, data) {
  return request.post(`/api/planning/${planId}/reoptimize`, data);
}

/**
 * 更新交通信息
 * @param {string|number} planId - 规划ID
 * @param {Object} data - 交通数据
 * @returns {Promise} 更新结果
 */
export function updateTraffic(planId, data) {
  return request.put(`/api/planning/${planId}/traffic`, data);
}

/**
 * 获取规划状态
 * @param {string|number} planId - 规划ID
 * @returns {Promise} 规划状态
 */
export function getPlanningStatus(planId) {
  return request.get(`/api/planning/${planId}/status`);
}
