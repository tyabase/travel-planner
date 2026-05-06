import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Input, Tag, Empty, Spin, message } from 'antd';
import {
  SearchOutlined,
  EnvironmentOutlined,
  RightOutlined,
  FireOutlined,
  CompassOutlined,
} from '@ant-design/icons';
import { searchCities, getHotCities } from '../../api/cities';
import { selectCity } from '../../store/travelStore';
import './CitySelect.css';

/**
 * 城市选择页面
 */
function CitySelect() {
  const navigate = useNavigate();
  const [keyword, setKeyword] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [hotCities, setHotCities] = useState([]);
  const [loading, setLoading] = useState(false);
  const [searching, setSearching] = useState(false);

  // 加载热门城市
  useEffect(() => {
    loadHotCities();
  }, []);

  async function loadHotCities() {
    setLoading(true);
    try {
      const data = await getHotCities();
      setHotCities(Array.isArray(data) ? data : mockHotCities);
    } catch (error) {
      console.error('加载热门城市失败:', error);
      // 使用模拟数据
      setHotCities(mockHotCities);
    } finally {
      setLoading(false);
    }
  }

  // 搜索城市
  async function handleSearch(value) {
    setKeyword(value);
    if (!value.trim()) {
      setSearchResults([]);
      return;
    }

    setSearching(true);
    try {
      const data = await searchCities(value.trim());
      setSearchResults(Array.isArray(data) ? data : []);
    } catch (error) {
      console.error('搜索城市失败:', error);
      // 使用模拟搜索结果
      const filtered = mockHotCities.filter(
        (city) =>
          city.name.includes(value) ||
          city.province.includes(value) ||
          city.description.includes(value)
      );
      setSearchResults(filtered);
    } finally {
      setSearching(false);
    }
  }

  // 选择城市
  function handleSelectCity(city) {
    selectCity(city);
    message.success(`已选择 ${city.name}`);
    navigate('/travel-request');
  }

  return (
    <div className="city-select-page">
      {/* 顶部 */}
      <div className="city-select-header">
        <h1>
          <CompassOutlined /> 选择目的地城市
        </h1>
        <p>选择您想要探索的城市，开启一段美好的旅程</p>
      </div>

      <div className="city-select-content">
        {/* 搜索框 */}
        <div className="city-search-card">
          <Input.Search
            placeholder="搜索城市名称，如：北京、上海、成都..."
            allowClear
            enterButton={<SearchOutlined />}
            size="large"
            onSearch={handleSearch}
            onChange={(e) => {
              if (!e.target.value) {
                setSearchResults([]);
              }
            }}
            loading={searching}
          />

          {/* 搜索结果 */}
          {searchResults.length > 0 && (
            <div className="city-search-results">
              {searchResults.map((city, index) => (
                <div
                  key={city.id || index}
                  className="city-result-item"
                  onClick={() => handleSelectCity(city)}
                >
                  <div className="city-result-icon">
                    <EnvironmentOutlined />
                  </div>
                  <div className="city-result-info">
                    <div className="city-result-name">
                      {city.name}
                      <Tag color="blue" style={{ marginLeft: 8, fontSize: 11 }}>
                        {city.province}
                      </Tag>
                    </div>
                    <div className="city-result-desc">{city.description}</div>
                  </div>
                  <RightOutlined className="city-result-arrow" />
                </div>
              ))}
            </div>
          )}

          {keyword && !searching && searchResults.length === 0 && (
            <div style={{ textAlign: 'center', padding: '20px 0', color: '#999' }}>
              未找到匹配的城市，请尝试其他关键词
            </div>
          )}
        </div>

        {/* 热门城市 */}
        <div className="city-section">
          <div className="city-section-title">
            <FireOutlined style={{ color: '#ff4d4f' }} />
            热门目的地
          </div>
          <div className="city-section-subtitle">
            探索最受欢迎的旅行城市
          </div>

          {loading ? (
            <div style={{ textAlign: 'center', padding: 40 }}>
              <Spin tip="加载中...">
                <div style={{ padding: 30 }} />
              </Spin>
            </div>
          ) : (
            <div className="city-grid">
              {hotCities.map((city, index) => (
                <div
                  key={city.id || index}
                  className="city-card"
                  onClick={() => handleSelectCity(city)}
                >
                  {city.image ? (
                    <img className="city-card-image" src={city.image} alt={city.name} />
                  ) : (
                    <div className="city-card-image-placeholder">
                      <EnvironmentOutlined />
                    </div>
                  )}
                  <div className="city-card-info">
                    <div className="city-card-name">{city.name}</div>
                    <div className="city-card-tags">
                      {city.tags?.map((tag, i) => (
                        <span key={i} className="city-card-tag">{tag}</span>
                      ))}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// 模拟热门城市数据
const mockHotCities = [
  {
    id: 1,
    name: '北京',
    province: '北京市',
    description: '千年古都，历史文化名城',
    tags: ['故宫', '长城', '胡同'],
    center: [116.404, 39.915],
  },
  {
    id: 2,
    name: '上海',
    province: '上海市',
    description: '国际化大都市，东方明珠',
    tags: ['外滩', '迪士尼', '美食'],
    center: [121.473, 31.230],
  },
  {
    id: 3,
    name: '成都',
    province: '四川省',
    description: '天府之国，美食之都',
    tags: ['熊猫', '火锅', '宽窄巷子'],
    center: [104.066, 30.572],
  },
  {
    id: 4,
    name: '杭州',
    province: '浙江省',
    description: '人间天堂，西湖美景',
    tags: ['西湖', '灵隐寺', '龙井'],
    center: [120.153, 30.287],
  },
  {
    id: 5,
    name: '西安',
    province: '陕西省',
    description: '十三朝古都，丝路起点',
    tags: ['兵马俑', '古城墙', '美食'],
    center: [108.940, 34.341],
  },
  {
    id: 6,
    name: '重庆',
    province: '重庆市',
    description: '山城雾都，火锅之城',
    tags: ['洪崖洞', '火锅', '夜景'],
    center: [106.551, 29.563],
  },
  {
    id: 7,
    name: '丽江',
    province: '云南省',
    description: '浪漫古城，雪山脚下',
    tags: ['古城', '玉龙雪山', '纳西文化'],
    center: [100.233, 26.872],
  },
  {
    id: 8,
    name: '三亚',
    province: '海南省',
    description: '热带天堂，阳光沙滩',
    tags: ['海滩', '潜水', '椰林'],
    center: [109.508, 18.247],
  },
];

export default CitySelect;
