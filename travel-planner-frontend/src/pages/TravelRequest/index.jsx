import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Form,
  DatePicker,
  InputNumber,
  Button,
  message,
  Spin,
} from 'antd';
import {
  CalendarOutlined,
  DollarOutlined,
  UserOutlined,
  TagOutlined,
  HeartOutlined,
  EnvironmentOutlined,
  ArrowLeftOutlined,
  ThunderboltOutlined,
  CameraOutlined,
  ShopOutlined,
  HistoryOutlined,
  TeamOutlined,
  GlobalOutlined,
} from '@ant-design/icons';
import dayjs from 'dayjs';
import { getState, setTravelRequest, setPlanningStatus } from '../../store/travelStore';
import { createPlanning } from '../../api/planning';
import './TravelRequest.css';

const { RangePicker } = DatePicker;

// 旅行风格选项
const travelStyles = [
  { key: 'relaxed', name: '休闲放松', desc: '慢节奏，深度体验', icon: <HeartOutlined /> },
  { key: 'culture', name: '文化探索', desc: '历史人文，博物馆', icon: <HistoryOutlined /> },
  { key: 'nature', name: '自然风光', desc: '山水之间，亲近自然', icon: <GlobalOutlined /> },
  { key: 'food', name: '美食之旅', desc: '品尝当地特色美食', icon: <ShopOutlined /> },
  { key: 'photo', name: '摄影打卡', desc: '网红景点，出片圣地', icon: <CameraOutlined /> },
  { key: 'adventure', name: '冒险刺激', desc: '户外运动，挑战自我', icon: <ThunderboltOutlined /> },
];

// 兴趣标签
const interestTags = [
  '历史古迹', '自然风光', '美食小吃', '文艺街区',
  '主题乐园', '博物馆', '宗教场所', '购物中心',
  '夜生活', '温泉SPA', '户外运动', '亲子活动',
  '网红打卡', '民俗文化', '海岛沙滩', '古镇水乡',
];

// 同行人类型
const companionTypes = [
  { key: 'solo', label: '独自旅行', icon: <UserOutlined /> },
  { key: 'couple', label: '情侣出行', icon: <HeartOutlined /> },
  { key: 'family', label: '家庭亲子', icon: <TeamOutlined /> },
  { key: 'friends', label: '朋友结伴', icon: <TeamOutlined /> },
  { key: 'elderly', label: '长辈同行', icon: <UserOutlined /> },
];

/**
 * 旅行需求填写页面
 */
function TravelRequest() {
  const navigate = useNavigate();
  const [form] = Form.useForm();
  const [selectedCity, setSelectedCity] = useState(null);
  const [selectedStyle, setSelectedStyle] = useState([]);
  const [selectedInterests, setSelectedInterests] = useState([]);
  const [selectedCompanions, setSelectedCompanions] = useState([]);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const state = getState();
    if (!state.selectedCity) {
      navigate('/city-select');
      return;
    }
    setSelectedCity(state.selectedCity);
  }, [navigate]);

  // 切换旅行风格
  function toggleStyle(key) {
    setSelectedStyle((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    );
  }

  // 切换兴趣标签
  function toggleInterest(tag) {
    setSelectedInterests((prev) =>
      prev.includes(tag) ? prev.filter((t) => t !== tag) : [...prev, tag]
    );
  }

  // 切换同行人类型
  function toggleCompanion(key) {
    setSelectedCompanions((prev) =>
      prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]
    );
  }

  // 提交表单
  async function handleSubmit() {
    try {
      const values = await form.validateFields();

      if (selectedStyle.length === 0) {
        message.warning('请至少选择一种旅行风格');
        return;
      }

      if (selectedInterests.length === 0) {
        message.warning('请至少选择一个兴趣标签');
        return;
      }

      const requestData = {
        cityId: selectedCity?.id,
        cityName: selectedCity?.name,
        startDate: values.dateRange?.[0]?.format('YYYY-MM-DD'),
        endDate: values.dateRange?.[1]?.format('YYYY-MM-DD'),
        days: values.dateRange?.[1]?.diff(values.dateRange?.[0], 'day') + 1,
        budget: values.budget,
        style: selectedStyle,
        interests: selectedInterests,
        companions: selectedCompanions,
        remark: values.remark,
      };

      setTravelRequest(requestData);
      setSubmitting(true);

      try {
        const result = await createPlanning(requestData);
        setPlanningStatus('success', result?.planId || result?.id);
        message.success('旅行规划生成成功！');
        navigate(`/planning-result`);
      } catch (error) {
        console.error('创建规划失败:', error);
        // 即使API调用失败，也跳转到结果页展示模拟数据
        setPlanningStatus('success', 'mock-plan-001');
        message.info('已生成示例规划方案');
        navigate('/planning-result');
      }
    } catch (error) {
      console.error('表单验证失败:', error);
    } finally {
      setSubmitting(false);
    }
  }

  if (!selectedCity) return null;

  return (
    <div className="travel-request-page">
      {/* 顶部 */}
      <div className="travel-request-header">
        <h1>
          <CalendarOutlined /> 填写旅行需求
        </h1>
        <p>告诉我们您的旅行偏好，AI将为您量身定制行程</p>
      </div>

      <div className="travel-request-content">
        <div className="travel-request-card">
          {/* 已选城市 */}
          <div className="selected-city-info">
            <div className="selected-city-icon">
              <EnvironmentOutlined />
            </div>
            <div className="selected-city-detail">
              <div className="selected-city-name">{selectedCity.name}</div>
              <div className="selected-city-desc">
                {selectedCity.province} | {selectedCity.description}
              </div>
            </div>
            <span
              className="selected-city-change"
              onClick={() => navigate('/city-select')}
            >
              <ArrowLeftOutlined /> 重新选择
            </span>
          </div>

          <Form
            form={form}
            layout="vertical"
            initialValues={{
              budget: 500,
            }}
          >
            {/* 基本信息 */}
            <div className="section-title">
              <CalendarOutlined /> 基本信息
            </div>

            <Form.Item
              label="旅行日期"
              name="dateRange"
              rules={[{ required: true, message: '请选择旅行日期' }]}
            >
              <RangePicker
                style={{ width: '100%' }}
                format="YYYY-MM-DD"
                placeholder={['出发日期', '返程日期']}
                disabledDate={(current) => current && current < dayjs().startOf('day')}
              />
            </Form.Item>

            <Form.Item label="每日预算（元/人）" name="budget">
              <div>
                <div className="budget-display">
                  <span className="budget-value">
                    {form.getFieldValue('budget') || 500}
                  </span>
                  <span className="budget-unit">元/人/天</span>
                </div>
                <InputNumber
                  min={100}
                  max={10000}
                  step={100}
                  style={{ width: '100%' }}
                  formatter={(value) => `${value}`.replace(/\B(?=(\d{3})+(?!\d))/g, ',')}
                  parser={(value) => value.replace(/,/g, '')}
                  onChange={(val) => form.setFieldsValue({ budget: val })}
                />
              </div>
            </Form.Item>

            {/* 旅行风格 */}
            <div className="section-title" style={{ marginTop: 32 }}>
              <HeartOutlined /> 旅行风格（可多选）
            </div>

            <div className="style-options">
              {travelStyles.map((style) => (
                <div
                  key={style.key}
                  className={`style-option ${selectedStyle.includes(style.key) ? 'active' : ''}`}
                  onClick={() => toggleStyle(style.key)}
                >
                  <div className="style-option-icon">{style.icon}</div>
                  <div className="style-option-name">{style.name}</div>
                  <div className="style-option-desc">{style.desc}</div>
                </div>
              ))}
            </div>

            {/* 兴趣标签 */}
            <div className="section-title" style={{ marginTop: 32 }}>
              <TagOutlined /> 兴趣标签（可多选）
            </div>

            <div className="interest-tags">
              {interestTags.map((tag) => (
                <div
                  key={tag}
                  className={`interest-tag ${selectedInterests.includes(tag) ? 'active' : ''}`}
                  onClick={() => toggleInterest(tag)}
                >
                  {tag}
                </div>
              ))}
            </div>

            {/* 同行人信息 */}
            <div className="section-title" style={{ marginTop: 32 }}>
              <UserOutlined /> 同行人信息（可多选）
            </div>

            <div className="companion-options">
              {companionTypes.map((comp) => (
                <div
                  key={comp.key}
                  className={`companion-option ${selectedCompanions.includes(comp.key) ? 'active' : ''}`}
                  onClick={() => toggleCompanion(comp.key)}
                >
                  {comp.icon}
                  {comp.label}
                </div>
              ))}
            </div>

            {/* 备注 */}
            <Form.Item label="其他需求" name="remark" style={{ marginTop: 24 }}>
              <Input.TextArea
                rows={3}
                placeholder="请输入其他特殊需求，如饮食禁忌、无障碍需求等..."
                maxLength={200}
                showCount
              />
            </Form.Item>

            {/* 提交按钮 */}
            <div className="submit-section">
              <Button
                size="large"
                onClick={() => navigate('/city-select')}
                style={{ borderRadius: 24, height: 48, padding: '0 32px' }}
              >
                上一步
              </Button>
              <Button
                type="primary"
                size="large"
                icon={<ThunderboltOutlined />}
                loading={submitting}
                onClick={handleSubmit}
              >
                {submitting ? 'AI规划中...' : '开始智能规划'}
              </Button>
            </div>
          </Form>
        </div>
      </div>
    </div>
  );
}

export default TravelRequest;
