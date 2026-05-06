import axios from 'axios';

// 创建axios实例
const request = axios.create({
  baseURL: 'http://localhost:8000',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
request.interceptors.request.use(
  (config) => {
    // 可在此处添加token等认证信息
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    console.error('请求错误:', error);
    return Promise.reject(error);
  }
);

// 响应拦截器
request.interceptors.response.use(
  (response) => {
    const { data } = response;
    // 如果后端返回统一格式 { code, data, message }
    if (data.code !== undefined && data.code !== 200 && data.code !== 0) {
      console.error('接口错误:', data.message);
      return Promise.reject(new Error(data.message || '请求失败'));
    }
    return data.data !== undefined ? data.data : data;
  },
  (error) => {
    if (error.response) {
      const { status, data } = error.response;
      const errorMessages = {
        400: '请求参数错误',
        401: '未授权，请重新登录',
        403: '拒绝访问',
        404: '请求资源不存在',
        500: '服务器内部错误',
      };
      const message = data?.message || errorMessages[status] || `请求失败 (${status})`;
      console.error('响应错误:', message);
      return Promise.reject(new Error(message));
    } else if (error.code === 'ECONNABORTED') {
      console.error('请求超时');
      return Promise.reject(new Error('请求超时，请稍后重试'));
    } else {
      console.error('网络错误:', error.message);
      return Promise.reject(new Error('网络连接失败，请检查网络'));
    }
  }
);

export default request;
