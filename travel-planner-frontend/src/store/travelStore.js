/**
 * 旅行规划全局状态管理 - 简单发布-订阅模式
 */

// 初始状态
const initialState = {
  selectedCity: null,        // 选中的城市
  travelRequest: null,       // 旅行需求
  attractions: [],           // 景点列表
  itinerary: null,           // 行程详情
  planningStatus: 'idle',    // 规划状态: idle | planning | success | error
  planId: null,              // 规划ID
  error: null,               // 错误信息
};

let state = { ...initialState };

// 订阅者列表
const listeners = new Set();

/**
 * 获取当前状态
 * @returns {Object} 当前状态
 */
export function getState() {
  return { ...state };
}

/**
 * 更新状态
 * @param {Object} partial - 部分状态更新
 */
export function setState(partial) {
  state = { ...state, ...partial };
  // 通知所有订阅者
  listeners.forEach((listener) => {
    try {
      listener(state);
    } catch (error) {
      console.error('状态订阅者执行出错:', error);
    }
  });
}

/**
 * 订阅状态变化
 * @param {Function} listener - 监听函数
 * @returns {Function} 取消订阅函数
 */
export function subscribe(listener) {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/**
 * 重置状态
 */
export function resetState() {
  setState({ ...initialState });
}

// ========== Action 函数 ==========

/**
 * 选择城市
 * @param {Object} city - 城市信息
 */
export function selectCity(city) {
  setState({ selectedCity: city });
}

/**
 * 设置旅行需求
 * @param {Object} request - 旅行需求
 */
export function setTravelRequest(request) {
  setState({ travelRequest: request });
}

/**
 * 设置景点列表
 * @param {Array} attractions - 景点列表
 */
export function setAttractions(attractions) {
  setState({ attractions });
}

/**
 * 设置行程详情
 * @param {Object} itinerary - 行程详情
 */
export function setItinerary(itinerary) {
  setState({ itinerary });
}

/**
 * 设置规划状态
 * @param {string} status - 规划状态
 * @param {string} planId - 规划ID
 */
export function setPlanningStatus(status, planId = null) {
  setState({ planningStatus: status, planId, error: null });
}

/**
 * 设置错误信息
 * @param {string} error - 错误信息
 */
export function setError(error) {
  setState({ error, planningStatus: 'error' });
}

/**
 * React Hook - 使用全局状态
 * @param {Function} selector - 状态选择器
 * @returns {Object} 选中的状态
 */
export function useTravelStore(selector) {
  // 这里返回一个简单的对象，组件中通过subscribe来监听变化
  // 实际使用时需要在组件中配合useState和useEffect
  if (selector) {
    return selector(state);
  }
  return { ...state };
}

export default {
  getState,
  setState,
  subscribe,
  resetState,
  selectCity,
  setTravelRequest,
  setAttractions,
  setItinerary,
  setPlanningStatus,
  setError,
  useTravelStore,
};
