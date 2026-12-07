import { Layout, Menu, Typography, Avatar, Button, Space, Tag, message } from "antd";

import {
  AppstoreOutlined,
  FileTextOutlined,
  TeamOutlined,
  BarChartOutlined,
  SettingOutlined,
  BookOutlined,
  LogoutOutlined,
} from "@ant-design/icons";

import { Link, Outlet, useLocation, useNavigate } from "react-router-dom";

import { useAuth } from "../contexts/AuthContext";

const { Header, Sider, Content } = Layout;
const { Title, Text } = Typography;

function MainLayout() {
  const location = useLocation();
  const navigate = useNavigate();

  const { user, logout } = useAuth();

  const isStudent = user?.role === "student";
  const isAdmin = user?.role === "admin";

  const handleLogout = () => {
    logout();
    message.success("Đã đăng xuất!");
    navigate("/login", { replace: true });
  };

  const menuItems = [
    {
      key: "/",
      icon: <AppstoreOutlined />,
      label: <Link to="/">Tổng quan</Link>,
    },
    ...(isStudent
      ? [
          {
            key: "/student/assignments",
            icon: <BookOutlined />,
            label: <Link to="/student/assignments">Bài tập của tôi</Link>,
          },
          {
            key: "/student/results",
            icon: <BarChartOutlined />,
            label: <Link to="/student/results">Kết quả của tôi</Link>,
          },
        ]
      : [
          {
            key: "/exams",
            icon: <FileTextOutlined />,
            label: <Link to="/exams">Quản lý đề thi</Link>,
          },
          {
            key: "/classes",
            icon: <TeamOutlined />,
            label: <Link to="/classes">Lớp học</Link>,
          },
          {
            key: "/assignments",
            icon: <BookOutlined />,
            label: <Link to="/assignments">Bài tập</Link>,
          },
          {
            key: "/results",
            icon: <BarChartOutlined />,
            label: <Link to="/results">Kết quả</Link>,
          },
        ]),
    {
      key: "/settings",
      icon: <SettingOutlined />,
      label: <Link to="/settings">Cài đặt</Link>,
    },
  ];

  const selectedKey = location.pathname.startsWith("/classes/")
    ? "/classes"
    : location.pathname.startsWith("/attempts/")
      ? "/student/assignments"
      : location.pathname;

  const roleLabel = isAdmin
    ? "Quản trị viên"
    : isStudent
      ? "Học sinh"
      : "Giáo viên";

  const avatarLabel = isAdmin ? "AD" : isStudent ? "HS" : "GV";

  return (
    <Layout className="app-layout">
      <Sider
        width={240}
        theme="light"
        breakpoint="lg"
        collapsedWidth="0"
        className="app-sider"
      >
        <div className="brand">
          <Title level={4}>Math Exercise AI</Title>
          <Text type="secondary">Learning Platform</Text>
        </div>

        <Menu
          mode="inline"
          selectedKeys={[selectedKey]}
          items={menuItems}
          className="app-menu"
        />
      </Sider>

      <Layout>
        <Header className="app-header">
          <Title level={5}>
            Hệ thống quản lý bài tập Toán
          </Title>

          <Space>
            <Tag color="blue">{roleLabel}</Tag>
            <Avatar>{avatarLabel}</Avatar>

            <Button
              type="text"
              icon={<LogoutOutlined />}
              onClick={handleLogout}
            >
              Đăng xuất
            </Button>
          </Space>
        </Header>

        <Content className="app-content">
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  );
}

export default MainLayout;
