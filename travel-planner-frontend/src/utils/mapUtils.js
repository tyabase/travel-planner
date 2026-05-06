/**
 * 地图工具函数 - 百度地图JavaScript API v3.0
 */

// 百度地图API地址
const BAIDU_MAP_API_URL = 'https://api.map.baidu.com/api?v=3.0';

// 百度地图AK（需要用户自行配置）
const BAIDU_MAP_AK = 'ZULq12ExOFc9MGj6IzglIUwhDuJZzuKp';

/**
 * 动态加载百度地图API
 * @param {string} ak - 百度地图AK
 * @returns {Promise} 加载完成
 */
export function loadBaiduMapScript(ak = BAIDU_MAP_AK) {
  return new Promise((resolve, reject) => {
    // 如果已经加载过，直接返回
    if (window.BMapGL) {
      resolve();
      return;
    }

    // 检查是否正在加载
    if (window.BMapLoading) {
      const checkInterval = setInterval(() => {
        if (window.BMapGL) {
          clearInterval(checkInterval);
          resolve();
        }
      }, 100);
      return;
    }

    window.BMapLoading = true;

    // 设置回调函数
    window.initBaiduMap = () => {
      window.BMapLoading = false;
      resolve();
    };

    const script = document.createElement('script');
    script.src = `${BAIDU_MAP_API_URL}&ak=${ak}&callback=initBaiduMap`;
    script.onerror = () => {
      window.BMapLoading = false;
      reject(new Error('百度地图API加载失败，请检查网络连接或AK配置'));
    };
    document.head.appendChild(script);
  });
}

/**
 * 初始化百度地图
 * @param {string} containerId - 地图容器ID
 * @param {Object} options - 地图配置
 * @param {Array} options.center - 中心点坐标 [lng, lat]
 * @param {number} options.zoom - 缩放级别
 * @returns {Promise<Object>} 地图实例
 */
export async function initBaiduMap(containerId, options = {}) {
  try {
    await loadBaiduMapScript();

    const map = new window.BMapGL.Map(containerId);

    // 设置中心点
    const centerPoint = options.center
      ? new window.BMapGL.Point(options.center[0], options.center[1])
      : new window.BMapGL.Point(116.404, 39.915); // 默认北京

    map.centerAndZoom(centerPoint, options.zoom || 12);

    // 启用地图功能
    map.enableScrollWheelZoom(true);
    map.enableDragging();
    map.enableDoubleClickZoom();

    // 添加地图控件
    map.addControl(new window.BMapGL.ZoomControl());
    map.addControl(new window.BMapGL.ScaleControl());

    return map;
  } catch (error) {
    console.error('初始化百度地图失败:', error);
    throw error;
  }
}

/**
 * 添加标注点
 * @param {Object} map - 地图实例
 * @param {Array} points - 标注点数组 [{lng, lat, title, content, icon}]
 * @returns {Array} 标注数组
 */
export function addMarkers(map, points = []) {
  const markers = [];

  points.forEach((point) => {
    const bPoint = new window.BMapGL.Point(point.lng, point.lat);
    const marker = new window.BMapGL.Marker(bPoint);

    // 添加标题
    if (point.title) {
      const label = new window.BMapGL.Label(point.title, {
        offset: new window.BMapGL.Size(20, -10),
      });
      label.setStyle({
        color: '#333',
        fontSize: '12px',
        backgroundColor: 'rgba(255,255,255,0.85)',
        border: '1px solid #ddd',
        borderRadius: '4px',
        padding: '2px 6px',
      });
      marker.setLabel(label);
    }

    // 添加点击事件
    if (point.content) {
      const infoWindow = new window.BMapGL.InfoWindow(point.content, {
        width: 250,
        height: 100,
      });
      marker.addEventListener('click', () => {
        map.openInfoWindow(infoWindow, bPoint);
      });
    }

    map.addOverlay(marker);
    markers.push(marker);
  });

  return markers;
}

/**
 * 绘制路线
 * @param {Object} map - 地图实例
 * @param {Array} routePoints - 路线点数组 [{lng, lat}]
 * @param {Object} options - 路线配置
 * @returns {Object} 路线覆盖物
 */
export function drawRoute(map, routePoints = [], options = {}) {
  if (!routePoints.length) return null;

  const points = routePoints.map(
    (p) => new window.BMapGL.Point(p.lng, p.lat)
  );

  const polyline = new window.BMapGL.Polyline(points, {
    strokeColor: options.color || '#1890ff',
    strokeWeight: options.weight || 5,
    strokeOpacity: options.opacity || 0.8,
    strokeStyle: options.style || 'solid',
  });

  map.addOverlay(polyline);
  return polyline;
}

/**
 * 清除所有覆盖物
 * @param {Object} map - 地图实例
 */
export function clearOverlays(map) {
  if (map) {
    map.clearOverlays();
  }
}

/**
 * 自适应视野
 * @param {Object} map - 地图实例
 * @param {Array} points - 坐标点数组 [{lng, lat}]
 * @param {Object} options - 配置
 */
export function fitView(map, points = [], options = {}) {
  if (!points.length) return;

  const viewPoints = points.map(
    (p) => new window.BMapGL.Point(p.lng, p.lat)
  );

  const viewport = map.getViewport(viewPoints);
  map.centerAndZoom(
    viewport.center,
    viewport.zoom - (options.zoomOffset || 1)
  );
}

/**
 * 根据地址获取坐标（地理编码）
 * @param {string} address - 地址
 * @returns {Promise<Object>} 坐标信息
 */
export function geocode(address) {
  return new Promise((resolve, reject) => {
    const geocoder = new window.BMapGL.Geocoder();
    geocoder.getPoint(address, (point) => {
      if (point) {
        resolve({ lng: point.lng, lat: point.lat });
      } else {
        reject(new Error('地址解析失败'));
      }
    });
  });
}

/**
 * 根据坐标获取地址（逆地理编码）
 * @param {number} lng - 经度
 * @param {number} lat - 纬度
 * @returns {Promise<string>} 地址
 */
export function reverseGeocode(lng, lat) {
  return new Promise((resolve, reject) => {
    const geocoder = new window.BMapGL.Geocoder();
    const point = new window.BMapGL.Point(lng, lat);
    geocoder.getLocation(point, (result) => {
      if (result) {
        resolve(result.address);
      } else {
        reject(new Error('坐标解析失败'));
      }
    });
  });
}
