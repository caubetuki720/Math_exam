import { useContext, useState } from "react";
import {
  Button,
  Card,
  Col,
  Form,
  Input,
  message,
  Row,
  Select,
  Space,
  Switch,
  Typography,
} from "antd";
import {
  BellOutlined,
  LockOutlined,
  SaveOutlined,
  SettingOutlined,
  UserOutlined,
} from "@ant-design/icons";
import { ThemeContext } from "../contexts/ThemeContext";

const { Title, Text } = Typography;

export default function SettingsPage() {
  const [profileForm] = Form.useForm();
  const [passwordForm] = Form.useForm();

  // Lấy chế độ giao diện từ App.jsx
  const { mode, handleChangeTheme } = useContext(ThemeContext);

  // Chế độ đang chọn trong Select
  const [selectedTheme, setSelectedTheme] = useState(mode);

  const [notifications, setNotifications] = useState({
    newStudent: true,
    assignmentSubmitted: true,
    deadlineReminder: false,
  });

  const handleSaveProfile = (values) => {
    console.log("Thông tin tài khoản:", values);
    message.success("Lưu thông tin tài khoản thành công!");
  };

  const handleChangePassword = (values) => {
    console.log("Yêu cầu đổi mật khẩu:", values);
    message.success("Đổi mật khẩu thành công!");
    passwordForm.resetFields();
  };

  const handleSaveNotifications = () => {
    console.log("Cài đặt thông báo:", notifications);
    message.success("Đã lưu cài đặt thông báo!");
  };

  // Đổi theme toàn website
  const handleSaveTheme = () => {
    handleChangeTheme(selectedTheme);

    message.success(
      selectedTheme === "dark"
        ? "Đã chuyển sang giao diện tối!"
        : "Đã chuyển sang giao diện sáng!"
    );
  };

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <Title level={2}>Cài đặt</Title>
        <Text type="secondary">
          Quản lý thông tin tài khoản và tùy chỉnh hệ thống.
        </Text>
      </div>

      <Space direction="vertical" size="large" style={{ width: "100%" }}>
        {/* THÔNG TIN CÁ NHÂN */}
        <Card
          title={
            <Space>
              <UserOutlined />
              Thông tin cá nhân
            </Space>
          }
        >
          <Form
            form={profileForm}
            layout="vertical"
            initialValues={{
              fullName: "Giáo viên Math AI",
              email: "teacher@example.com",
              phone: "0123456789",
            }}
            onFinish={handleSaveProfile}
          >
            <Row gutter={16}>
              <Col xs={24} md={12}>
                <Form.Item
                  label="Họ và tên"
                  name="fullName"
                  rules={[
                    {
                      required: true,
                      message: "Vui lòng nhập họ tên!",
                    },
                  ]}
                >
                  <Input placeholder="Nhập họ và tên" />
                </Form.Item>
              </Col>

              <Col xs={24} md={12}>
                <Form.Item
                  label="Email"
                  name="email"
                  rules={[
                    {
                      required: true,
                      message: "Vui lòng nhập email!",
                    },
                    {
                      type: "email",
                      message: "Email không hợp lệ!",
                    },
                  ]}
                >
                  <Input placeholder="Nhập email" />
                </Form.Item>
              </Col>

              <Col xs={24} md={12}>
                <Form.Item label="Số điện thoại" name="phone">
                  <Input placeholder="Nhập số điện thoại" />
                </Form.Item>
              </Col>
            </Row>

            <Button
              type="primary"
              htmlType="submit"
              icon={<SaveOutlined />}
            >
              Lưu thông tin
            </Button>
          </Form>
        </Card>

        {/* BẢO MẬT */}
        <Card
          title={
            <Space>
              <LockOutlined />
              Bảo mật tài khoản
            </Space>
          }
        >
          <Form
            form={passwordForm}
            layout="vertical"
            onFinish={handleChangePassword}
          >
            <Row gutter={16}>
              <Col xs={24} md={8}>
                <Form.Item
                  label="Mật khẩu hiện tại"
                  name="currentPassword"
                  rules={[
                    {
                      required: true,
                      message: "Vui lòng nhập mật khẩu hiện tại!",
                    },
                  ]}
                >
                  <Input.Password placeholder="Mật khẩu hiện tại" />
                </Form.Item>
              </Col>

              <Col xs={24} md={8}>
                <Form.Item
                  label="Mật khẩu mới"
                  name="newPassword"
                  rules={[
                    {
                      required: true,
                      message: "Vui lòng nhập mật khẩu mới!",
                    },
                    {
                      min: 8,
                      message: "Mật khẩu phải có ít nhất 8 ký tự!",
                    },
                  ]}
                >
                  <Input.Password placeholder="Mật khẩu mới" />
                </Form.Item>
              </Col>

              <Col xs={24} md={8}>
                <Form.Item
                  label="Xác nhận mật khẩu mới"
                  name="confirmPassword"
                  dependencies={["newPassword"]}
                  rules={[
                    {
                      required: true,
                      message: "Vui lòng xác nhận mật khẩu!",
                    },
                    ({ getFieldValue }) => ({
                      validator(_, value) {
                        if (
                          !value ||
                          getFieldValue("newPassword") === value
                        ) {
                          return Promise.resolve();
                        }

                        return Promise.reject(
                          new Error("Mật khẩu xác nhận không khớp!")
                        );
                      },
                    }),
                  ]}
                >
                  <Input.Password placeholder="Nhập lại mật khẩu mới" />
                </Form.Item>
              </Col>
            </Row>

            <Button
              type="primary"
              htmlType="submit"
              icon={<LockOutlined />}
            >
              Đổi mật khẩu
            </Button>
          </Form>
        </Card>

        {/* THÔNG BÁO */}
        <Card
          title={
            <Space>
              <BellOutlined />
              Cài đặt thông báo
            </Space>
          }
        >
          <Space
            direction="vertical"
            size="large"
            style={{ width: "100%" }}
          >
            <Row justify="space-between" align="middle">
              <Col flex="auto">
                <Text strong>Học sinh mới tham gia lớp</Text>
                <br />
                <Text type="secondary">
                  Nhận thông báo khi có học sinh tham gia lớp học.
                </Text>
              </Col>

              <Switch
                checked={notifications.newStudent}
                onChange={(checked) =>
                  setNotifications((prev) => ({
                    ...prev,
                    newStudent: checked,
                  }))
                }
              />
            </Row>

            <Row justify="space-between" align="middle">
              <Col flex="auto">
                <Text strong>Học sinh nộp bài</Text>
                <br />
                <Text type="secondary">
                  Nhận thông báo khi học sinh hoàn thành bài tập.
                </Text>
              </Col>

              <Switch
                checked={notifications.assignmentSubmitted}
                onChange={(checked) =>
                  setNotifications((prev) => ({
                    ...prev,
                    assignmentSubmitted: checked,
                  }))
                }
              />
            </Row>

            <Row justify="space-between" align="middle">
              <Col flex="auto">
                <Text strong>Nhắc nhở hạn nộp bài</Text>
                <br />
                <Text type="secondary">
                  Nhận nhắc nhở khi bài tập sắp đến hạn.
                </Text>
              </Col>

              <Switch
                checked={notifications.deadlineReminder}
                onChange={(checked) =>
                  setNotifications((prev) => ({
                    ...prev,
                    deadlineReminder: checked,
                  }))
                }
              />
            </Row>

            <Button
              type="primary"
              icon={<SaveOutlined />}
              onClick={handleSaveNotifications}
            >
              Lưu cài đặt thông báo
            </Button>
          </Space>
        </Card>

        {/* GIAO DIỆN */}
        <Card
          title={
            <Space>
              <SettingOutlined />
              Giao diện hệ thống
            </Space>
          }
        >
          <Row gutter={16} align="middle">
            <Col xs={24} md={12}>
              <Text strong>Chế độ hiển thị</Text>
              <br />
              <Text type="secondary">
                Chọn giao diện bạn muốn sử dụng.
              </Text>
            </Col>

            <Col xs={24} md={8}>
              <Select
                style={{ width: "100%" }}
                value={selectedTheme}
                onChange={setSelectedTheme}
                options={[
                  { value: "light", label: "Sáng" },
                  { value: "dark", label: "Tối" },
                ]}
              />
            </Col>

            <Col xs={24} md={4}>
              <Button
                type="primary"
                icon={<SaveOutlined />}
                onClick={handleSaveTheme}
                block
              >
                Lưu
              </Button>
            </Col>
          </Row>
        </Card>
      </Space>
    </div>
  );
}
