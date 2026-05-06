import dayjs from 'dayjs';

/**
 * 格式化时长
 * @param {number} minutes - 分钟数
 * @returns {string} 格式化后的时长字符串
 */
export function formatDuration(minutes) {
  if (!minutes && minutes !== 0) return '--';

  if (minutes < 60) {
    return `${minutes}分钟`;
  }

  const hours = Math.floor(minutes / 60);
  const mins = minutes % 60;

  if (mins === 0) {
    return `${hours}小时`;
  }

  return `${hours}小时${mins}分钟`;
}

/**
 * 格式化距离
 * @param {number} meters - 米数
 * @returns {string} 格式化后的距离字符串
 */
export function formatDistance(meters) {
  if (!meters && meters !== 0) return '--';

  if (meters < 1000) {
    return `${Math.round(meters)}米`;
  }

  const km = meters / 1000;
  if (km < 10) {
    return `${km.toFixed(1)}公里`;
  }

  return `${Math.round(km)}公里`;
}

/**
 * 格式化日期
 * @param {string|Date} date - 日期
 * @param {string} format - 格式模板
 * @returns {string} 格式化后的日期字符串
 */
export function formatDate(date, format = 'YYYY年MM月DD日') {
  if (!date) return '--';
  return dayjs(date).format(format);
}

/**
 * 格式化时间
 * @param {string|Date} time - 时间
 * @param {string} format - 格式模板
 * @returns {string} 格式化后的时间字符串
 */
export function formatTime(time, format = 'HH:mm') {
  if (!time) return '--';
  return dayjs(time).format(format);
}

/**
 * 格式化日期时间
 * @param {string|Date} dateTime - 日期时间
 * @returns {string} 格式化后的日期时间字符串
 */
export function formatDateTime(dateTime) {
  if (!dateTime) return '--';
  return dayjs(dateTime).format('YYYY年MM月DD日 HH:mm');
}

/**
 * 格式化价格
 * @param {number} price - 价格
 * @returns {string} 格式化后的价格字符串
 */
export function formatPrice(price) {
  if (!price && price !== 0) return '免费';
  return `¥${price.toFixed(price % 1 === 0 ? 0 : 2)}`;
}

/**
 * 格式化评分
 * @param {number} score - 评分
 * @param {number} maxScore - 最高评分
 * @returns {string} 格式化后的评分字符串
 */
export function formatScore(score, maxScore = 5) {
  if (!score && score !== 0) return '--';
  return `${score.toFixed(1)}/${maxScore}`;
}

/**
 * 获取星期几
 * @param {string|Date} date - 日期
 * @returns {string} 星期几
 */
export function getWeekDay(date) {
  const weekDays = ['日', '一', '二', '三', '四', '五', '六'];
  const day = dayjs(date).day();
  return `周${weekDays[day]}`;
}

/**
 * 计算日期范围
 * @param {string} startDate - 开始日期
 * @param {number} days - 天数
 * @returns {Array} 日期数组
 */
export function getDateRange(startDate, days) {
  const dates = [];
  for (let i = 0; i < days; i++) {
    dates.push(dayjs(startDate).add(i, 'day').format('YYYY-MM-DD'));
  }
  return dates;
}
