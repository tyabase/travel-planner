import { useEffect, useRef, useState } from 'react';
import { Spin, Result, Button } from 'antd';
import { EnvironmentOutlined } from '@ant-design/icons';
import { initBaiduMap, addMarkers, drawRoute, clearOverlays, fitView } from '../../utils/mapUtils';
import './MapView.css';

/**
 * 百度地图展示组件
 * @param {Object} props
 * @param {Array} props.center - 中心点坐标 [lng, lat]
 * @param {number} props.zoom - 缩放级别
 * @param {Array} props.markers - 标注点数组 [{lng, lat, title, content}]
 * @param {Array} props.routes - 路线数组 [[{lng, lat}, ...]]
 * @param {Function} props.onMarkerClick - 标注点击回调
 * @param {string} props.height - 地图高度
 * @param {string} props.ak - 百度地图AK
 */
function MapView({
  center,
  zoom = 12,
  markers = [],
  routes = [],
  onMarkerClick,
  height = '400px',
  ak,
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // 初始化地图
  useEffect(() => {
    let isMounted = true;

    async function initMap() {
      try {
        setLoading(true);
        setError(null);

        const map = await initBaiduMap('baidu-map-container', {
          center,
          zoom,
        });

        if (!isMounted) return;

        mapRef.current = map;
        setLoading(false);
      } catch (err) {
        if (!isMounted) return;
        console.error('地图初始化失败:', err);
        setError(err.message);
        setLoading(false);
      }
    }

    initMap();

    return () => {
      isMounted = false;
      if (mapRef.current) {
        mapRef.current = null;
      }
    };
  }, []);

  // 更新标注和路线
  useEffect(() => {
    if (!mapRef.current) return;

    const map = mapRef.current;
    clearOverlays(map);

    // 添加标注
    if (markers.length > 0) {
      const markerInstances = addMarkers(map, markers);

      // 绑定点击事件
      if (onMarkerClick) {
        markerInstances.forEach((marker, index) => {
          marker.addEventListener('click', () => {
            onMarkerClick(markers[index], index);
          });
        });
      }
    }

    // 绘制路线
    if (routes.length > 0) {
      const colors = ['#1890ff', '#52c41a', '#faad14', '#ff4d4f', '#722ed1'];
      routes.forEach((route, index) => {
        drawRoute(map, route, {
          color: colors[index % colors.length],
          weight: 5,
          opacity: 0.8,
        });
      });
    }

    // 自适应视野
    const allPoints = [...markers];
    routes.forEach((route) => allPoints.push(...route));
    if (allPoints.length > 0) {
      fitView(map, allPoints);
    }
  }, [markers, routes, onMarkerClick]);

  // 更新中心点
  useEffect(() => {
    if (mapRef.current && center) {
      const point = new window.BMapGL.Point(center[0], center[1]);
      mapRef.current.panTo(point);
    }
  }, [center]);

  if (error) {
    return (
      <div className="map-view-container" style={{ height }}>
        <div className="map-error">
          <EnvironmentOutlined />
          <p>{error}</p>
          <Button type="primary" size="small" onClick={() => window.location.reload()}>
            重新加载
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="map-view-container" style={{ height }}>
      {loading && (
        <div className="map-loading">
          <Spin size="large" tip="地图加载中...">
            <div style={{ padding: 40 }} />
          </Spin>
        </div>
      )}
      <div
        id="baidu-map-container"
        className="baidu-map"
        style={{ height, opacity: loading ? 0 : 1 }}
      />
    </div>
  );
}

export default MapView;
