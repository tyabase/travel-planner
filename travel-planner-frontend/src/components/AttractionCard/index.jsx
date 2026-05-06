import { Tag } from 'antd';
import {
  FireOutlined,
  ClockCircleOutlined,
  EnvironmentOutlined,
  RightOutlined,
} from '@ant-design/icons';
import ScoreBar from '../ScoreBar';
import { formatPrice } from '../../utils/formatUtils';
import './AttractionCard.css';

/**
 * 景点卡片组件
 * @param {Object} props
 * @param {Object} props.attraction - 景点信息
 * @param {number} props.score - 评分
 * @param {Function} props.onClick - 点击回调
 * @param {boolean} props.selected - 是否选中
 */
function AttractionCard({ attraction, score, onClick, selected = false }) {
  const {
    name = '未知景点',
    type = '景点',
    rating = 0,
    popularity = 0,
    ticketPrice,
    image,
    address,
    openTime,
    tags = [],
  } = attraction || {};

  const displayScore = score || rating;

  return (
    <div
      className={`attraction-card ${selected ? 'selected' : ''}`}
      onClick={onClick}
    >
      {/* 景点图片 */}
      {image ? (
        <img className="attraction-card-image" src={image} alt={name} />
      ) : (
        <div className="attraction-card-image-placeholder">
          <EnvironmentOutlined />
        </div>
      )}

      {/* 景点信息 */}
      <div className="attraction-card-body">
        {/* 标题和类型 */}
        <div className="attraction-card-title">
          <span style={{ flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {name}
          </span>
          <Tag className="attraction-card-type">{type}</Tag>
        </div>

        {/* 元信息 */}
        <div className="attraction-card-meta">
          {address && (
            <span className="meta-item">
              <EnvironmentOutlined />
              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: 120 }}>
                {address}
              </span>
            </span>
          )}
          {openTime && (
            <span className="meta-item">
              <ClockCircleOutlined />
              {openTime}
            </span>
          )}
        </div>

        {/* 评分条 */}
        <div className="attraction-card-score">
          <ScoreBar
            score={displayScore}
            maxScore={5}
            showValue
          />
        </div>

        {/* 热度标签 */}
        {tags.length > 0 && (
          <div style={{ marginBottom: 8, display: 'flex', flexWrap: 'wrap', gap: 4 }}>
            {tags.slice(0, 3).map((tag, index) => (
              <Tag key={index} color="blue" style={{ margin: 0, fontSize: 11 }}>
                {tag}
              </Tag>
            ))}
          </div>
        )}

        {/* 底部：价格和操作 */}
        <div className="attraction-card-footer">
          <span className={`attraction-card-price ${!ticketPrice ? 'free' : ''}`}>
            {formatPrice(ticketPrice)}
            {ticketPrice ? <span className="price-unit">/人</span> : null}
          </span>
          {popularity > 0 && (
            <span className="meta-item" style={{ fontSize: 12, color: '#faad14' }}>
              <FireOutlined />
              热度 {popularity}
            </span>
          )}
          <span className="attraction-card-action">
            详情 <RightOutlined style={{ fontSize: 10 }} />
          </span>
        </div>
      </div>
    </div>
  );
}

export default AttractionCard;
