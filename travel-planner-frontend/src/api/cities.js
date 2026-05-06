import request from './index';

/**
 * 搜索城市
 * @param {string} keyword - 搜索关键词
 * @returns {Promise} 城市列表
 */
export function searchCities(keyword) {
  return request.get('/api/cities/search', {
    params: { keyword },
  });
}

/**
 * 获取城市详情
 * @param {string|number} cityId - 城市ID
 * @returns {Promise} 城市信息
 */
export function getCityInfo(cityId) {
  return request.get(`/api/cities/${cityId}`);
}

/**
 * 获取热门城市列表
 * @returns {Promise} 热门城市列表
 */
export function getHotCities() {
  return request.get('/api/cities/hot');
}
