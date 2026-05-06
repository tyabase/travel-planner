import request from './index';

/**
 * 获取行程详情
 * @param {string|number} planId - 规划ID
 * @returns {Promise} 行程详情
 */
export function getItinerary(planId) {
  return request.get(`/api/itinerary/${planId}`);
}

/**
 * 更新行程
 * @param {string|number} planId - 规划ID
 * @param {Object} data - 更新数据
 * @returns {Promise} 更新结果
 */
export function updateItinerary(planId, data) {
  return request.put(`/api/itinerary/${planId}`, data);
}

/**
 * 导出行程
 * @param {string|number} planId - 规划ID
 * @param {string} format - 导出格式 (pdf/image/json)
 * @returns {Promise} 导出文件
 */
export function exportItinerary(planId, format = 'pdf') {
  return request.get(`/api/itinerary/${planId}/export`, {
    params: { format },
    responseType: format === 'json' ? 'json' : 'blob',
  });
}

/**
 * 分享行程
 * @param {string|number} planId - 规划ID
 * @returns {Promise} 分享链接
 */
export function shareItinerary(planId) {
  return request.post(`/api/itinerary/${planId}/share`);
}
