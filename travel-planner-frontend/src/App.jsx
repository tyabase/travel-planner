import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import Home from './pages/Home';
import CitySelect from './pages/CitySelect';
import TravelRequest from './pages/TravelRequest';
import PlanningResult from './pages/PlanningResult';
import ItineraryDetail from './pages/ItineraryDetail';
import './App.css';

// Ant Design 主题配置
const theme = {
  token: {
    colorPrimary: '#1890ff',
    borderRadius: 8,
    colorBgContainer: '#ffffff',
    fontSize: 14,
    fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, "Noto Sans", sans-serif, "Apple Color Emoji", "Segoe UI Emoji"',
  },
  components: {
    Button: {
      borderRadius: 8,
      controlHeight: 40,
    },
    Input: {
      borderRadius: 8,
      controlHeight: 40,
    },
    Card: {
      borderRadius: 12,
    },
    Tag: {
      borderRadiusSM: 6,
    },
  },
};

/**
 * 主应用组件 - 路由配置
 */
function App() {
  return (
    <ConfigProvider locale={zhCN} theme={theme}>
      <Router>
        <div className="app-container">
          <Routes>
            {/* 首页 */}
            <Route path="/" element={<Home />} />
            {/* 城市选择 */}
            <Route path="/city-select" element={<CitySelect />} />
            {/* 旅行需求填写 */}
            <Route path="/travel-request" element={<TravelRequest />} />
            {/* 规划结果 */}
            <Route path="/planning-result" element={<PlanningResult />} />
            {/* 行程详情 */}
            <Route path="/itinerary/:planId" element={<ItineraryDetail />} />
          </Routes>
        </div>
      </Router>
    </ConfigProvider>
  );
}

export default App;
