import request from './index';

/**
 * 搜索景点
 * @param {Object} params - 搜索参数
 * @param {string} params.cityId - 城市ID
 * @param {string} params.keyword - 搜索关键词
 * @param {string} params.type - 景点类型
 * @param {number} params.page - 页码
 * @param {number} params.pageSize - 每页数量
 * @returns {Promise} 景点列表
 */
export function searchAttractions(params) {
  return request.get('/api/attractions/search', {
    params,
  });
}

/**
 * 获取景点详情
 * @param {string|number} id - 景点ID
 * @returns {Promise} 景点详情
 */
export function getAttractionDetail(id) {
  return request.get(`/api/attractions/${id}`);
}

/**
 * 获取城市推荐景点
 * @param {string|number} cityId - 城市ID
 * @returns {Promise} 推荐景点列表
 */
export function getRecommendedAttractions(cityId) {
  return request.get('/api/attractions/recommended', {
    params: { cityId },
  });
}
