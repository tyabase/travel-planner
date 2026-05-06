import { useState } from 'react';
import {
  WarningOutlined,
  CloseCircleOutlined,
  InfoCircleOutlined,
  CheckCircleOutlined,
  CloseOutlined,
  BulbOutlined,
} from '@ant-design/icons';
import './TrafficAlert.css';

/**
 * 交通提醒组件
 * @param {Object} props
 * @param {Array} props.alerts - 提醒数组 [{level, title, message, suggestion}]
 * @param {Function} props.onDismiss - 关闭回调
 */

// 级别对应的图标
const levelIcons = {
  warning: <WarningOutlined />,
  error: <CloseCircleOutlined />,
  info: <InfoCircleOutlined />,
  success: <CheckCircleOutlined />,
};

// 级别对应的中文标签
const levelLabels = {
  warning: '注意',
  error: '警告',
  info: '提示',
  success: '正常',
};

function TrafficAlert({ alerts = [], onDismiss }) {
  const [dismissedIds, setDismissedIds] = useState(new Set());

  // 过滤已关闭的提醒
  const visibleAlerts = alerts.filter(
    (alert) => !dismissedIds.has(alert.id || alert.title)
  );

  if (visibleAlerts.length === 0) return null;

  const handleDismiss = (alert) => {
    const id = alert.id || alert.title;
    setDismissedIds((prev) => new Set([...prev, id]));
    onDismiss?.(alert);
  };

  const handleDismissAll = () => {
    const ids = visibleAlerts.map((a) => a.id || a.title);
    setDismissedIds((prev) => new Set([...prev, ...ids]));
    onDismiss?.(null);
  };

  return (
    <div className="traffic-alert-container">
      {/* 头部 */}
      <div className="traffic-alert-header">
        <span className="traffic-alert-header-title">
          <WarningOutlined style={{ color: '#faad14' }} />
          交通提醒
          <span className="traffic-alert-count">{visibleAlerts.length}</span>
        </span>
        <CloseOutlined
          className="traffic-alert-dismiss"
          onClick={handleDismissAll}
          title="全部关闭"
        />
      </div>

      {/* 提醒列表 */}
      {visibleAlerts.map((alert, index) => {
        const level = alert.level || 'info';
        return (
          <div key={alert.id || index} className={`traffic-alert-item level-${level}`}>
            <span className="traffic-alert-icon">
              {levelIcons[level]}
            </span>
            <div className="traffic-alert-content">
              <div className="traffic-alert-title">
                [{levelLabels[level]}] {alert.title}
              </div>
              {alert.message && (
                <div className="traffic-alert-message">{alert.message}</div>
              )}
              {alert.suggestion && (
                <div className="traffic-alert-suggestion">
                  <BulbOutlined />
                  {alert.suggestion}
                </div>
              )}
            </div>
            <CloseOutlined
              className="traffic-alert-dismiss"
              onClick={() => handleDismiss(alert)}
              title="关闭"
            />
          </div>
        );
      })}
    </div>
  );
}

export default TrafficAlert;
