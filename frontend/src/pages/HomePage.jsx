import { Card, Col, Row, Typography } from "antd";
import {
  FileTextOutlined,
  TeamOutlined,
  BookOutlined,
  BarChartOutlined,
} from "@ant-design/icons";

const { Title, Paragraph } = Typography;

function HomePage() {
  return (
    <div>
      <Title level={3}>Tổng quan</Title>
      <Paragraph type="secondary">
        Chào mừng đến với hệ thống Math Exercise AI.
      </Paragraph>

      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} xl={6}>
          <Card>
            <FileTextOutlined className="stat-icon" />
            <Title level={4}>Quản lý đề</Title>
            <Paragraph type="secondary">
              Tạo và quản lý đề Toán.
            </Paragraph>
          </Card>
        </Col>

        <Col xs={24} sm={12} xl={6}>
          <Card>
            <TeamOutlined className="stat-icon" />
            <Title level={4}>Lớp học</Title>
            <Paragraph type="secondary">
              Quản lý lớp và học sinh.
            </Paragraph>
          </Card>
        </Col>

        <Col xs={24} sm={12} xl={6}>
          <Card>
            <BookOutlined className="stat-icon" />
            <Title level={4}>Bài tập</Title>
            <Paragraph type="secondary">
              Theo dõi bài tập được giao.
            </Paragraph>
          </Card>
        </Col>

        <Col xs={24} sm={12} xl={6}>
          <Card>
            <BarChartOutlined className="stat-icon" />
            <Title level={4}>Kết quả</Title>
            <Paragraph type="secondary">
              Theo dõi kết quả học tập.
            </Paragraph>
          </Card>
        </Col>
      </Row>
    </div>
  );
}

export default HomePage;
