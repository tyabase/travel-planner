import { useMemo } from 'react';
import { Tooltip } from 'antd';
import './ScoreBar.css';

/**
 * 评分可视化组件
 * @param {Object} props
 * @param {number} props.score - 当前评分
 * @param {number} props.maxScore - 最高评分
 * @param {string} props.label - 标签文字
 * @param {string} props.color - 颜色主题 (red/orange/yellow/green/blue/purple)
 * @param {boolean} props.showValue - 是否显示分值
 * @param {number} props.size - 尺寸 (small/medium/large)
 */
function ScoreBar({
  score = 0,
  maxScore = 5,
  label,
  color,
  showValue = true,
  size = 'medium',
}) {
  // 根据评分自动选择颜色
  const displayColor = useMemo(() => {
    if (color) return `color-${color}`;
    const ratio = score / maxScore;
    if (ratio >= 0.8) return 'color-green';
    if (ratio >= 0.6) return 'color-blue';
    if (ratio >= 0.4) return 'color-yellow';
    if (ratio >= 0.2) return 'color-orange';
    return 'color-red';
  }, [score, maxScore, color]);

  // 根据尺寸调整高度
  const trackHeight = size === 'small' ? 4 : size === 'large' ? 12 : 8;
  const fontSize = size === 'small' ? 12 : size === 'large' ? 18 : 14;

  const percentage = maxScore > 0 ? Math.min((score / maxScore) * 100, 100) : 0;

  return (
    <Tooltip title={`${label ? label + ' ' : ''}${score.toFixed(1)} / ${maxScore}`}>
      <div className="score-bar">
        {label && (
          <span className="score-bar-label">{label}</span>
        )}
        <div
          className="score-bar-track"
          style={{ height: trackHeight }}
        >
          <div
            className={`score-bar-fill ${displayColor}`}
            style={{ width: `${percentage}%` }}
          />
        </div>
        {showValue && (
          <span
            className="score-bar-value"
            style={{ fontSize, color: score >= maxScore * 0.8 ? '#52c41a' : '#333' }}
          >
            {score.toFixed(1)}
          </span>
        )}
      </div>
    </Tooltip>
  );
}

export default ScoreBar;
