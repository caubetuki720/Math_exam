import { Card, Empty, Typography } from "antd";

const { Title, Paragraph } = Typography;

function FeaturePage({ title, description }) {
  return (
    <div>
      <Title level={3}>{title}</Title>
      <Paragraph type="secondary">{description}</Paragraph>

      <Card>
        <Empty
          description="Chức năng đang được phát triển"
        />
      </Card>
    </div>
  );
}

export default FeaturePage;
