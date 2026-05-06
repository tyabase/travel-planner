import { Timeline, Tag } from 'antd';
import {
  ClockCircleOutlined,
  CarOutlined,
  EnvironmentOutlined,
  SwapRightOutlined,
  HourglassOutlined,
} from '@ant-design/icons';
import { formatDuration, formatDistance } from '../../utils/formatUtils';
import './RouteTimeline.css';

/**
 * 路线时间线组件
 * @param {Object} props
 * @param {Array} props.segments - 路线段数组
 * @param {Function} props.onSegmentClick - 路线段点击回调
 * @param {string} props.title - 标题
 */
function RouteTimeline({ segments = [], onSegmentClick, title = '行程路线' }) {
  if (!segments.length) {
    return (
      <div className="route-timeline">
        <div className="timeline-header">
          <span className="timeline-title">{title}</span>
        </div>
        <div style={{ textAlign: 'center', padding: '40px 0', color: '#999' }}>
          暂无行程数据
        </div>
      </div>
    );
  }

  // 计算总时长和总距离
  const totalDuration = segments.reduce((sum, seg) => sum + (seg.duration || 0), 0);
  const totalDistance = segments.reduce((sum, seg) => sum + (seg.distance || 0), 0);

  return (
    <div className="route-timeline">
      <div className="timeline-header">
        <span className="timeline-title">{title}</span>
        <span className="timeline-summary">
          共 {segments.length} 个景点 | {formatDuration(totalDuration)} | {formatDistance(totalDistance)}
        </span>
      </div>

      <Timeline
        mode="left"
        items={segments.map((segment, index) => {
          const {
            name = '未知地点',
            startTime,
            endTime,
            duration,
            distance,
            transport,
            type,
            description,
          } = segment;

          return {
            key: index,
            dot: type === 'transport' ? (
              <CarOutlined style={{ fontSize: '16px', color: '#1890ff' }} />
            ) : (
              <EnvironmentOutlined style={{ fontSize: '16px', color: '#52c41a' }} />
            ),
            children: (
              <div>
                {/* 交通段 */}
                {index > 0 && segments[index - 1].transport && (
                  <div className="segment-transport">
                    <div className="transport-line" />
                    <div className="transport-info">
                      <SwapRightOutlined />
                      {segments[index - 1].transport}
                      {duration > 0 && ` | ${formatDuration(duration)}`}
                      {distance > 0 && ` | ${formatDistance(distance)}`}
                    </div>
                    <div className="transport-line" />
                  </div>
                )}

                {/* 景点卡片 */}
                <div
                  className="segment-card"
                  onClick={() => onSegmentClick?.(segment, index)}
                >
                  <div className="segment-card-header">
                    <span className="segment-card-name">
                      {name}
                      {type && (
                        <Tag color="blue" style={{ margin: 0, fontSize: 11 }}>
                          {type}
                        </Tag>
                      )}
                    </span>
                    {startTime && (
                      <span className="segment-card-time">
                        <ClockCircleOutlined /> {startTime}
                        {endTime && ` - ${endTime}`}
                      </span>
                    )}
                  </div>

                  {description && (
                    <p style={{ fontSize: 13, color: '#666', margin: '4px 0 8px' }}>
                      {description}
                    </p>
                  )}

                  <div className="segment-card-info">
                    {duration > 0 && (
                      <span className="info-item">
                        <HourglassOutlined />
                        游玩 {formatDuration(duration)}
                      </span>
                    )}
                    {distance > 0 && (
                      <span className="info-item">
                        <EnvironmentOutlined />
                        {formatDistance(distance)}
                      </span>
                    )}
                  </div>
                </div>
              </div>
            ),
          };
        })}
      />
    </div>
  );
}

export default RouteTimeline;
