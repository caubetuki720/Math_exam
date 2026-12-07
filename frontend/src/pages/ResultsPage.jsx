import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Alert, Button, Card, Col, Descriptions, Empty, Input, Modal, Row, Select,
  Space, Spin, Statistic, Table, Tag, Typography, message,
} from "antd";
import { ReloadOutlined, SearchOutlined, TrophyOutlined, TeamOutlined, CheckCircleOutlined, EyeOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import api from "../services/api";

const { Title, Text, Paragraph } = Typography;
const statusLabels = {
  submitted: "Đã nộp",
  expired: "Hết giờ",
  in_progress: "Đang làm",
  not_started: "Chưa bắt đầu",
};
const getError = (error) => error?.response?.data?.detail || error?.message || "Không thể tải dữ liệu";
const eventLabels = {
  tab_hidden: "Chuyển sang tab khác / ẩn trang",
  window_blur: "Cửa sổ mất tiêu điểm",
  fullscreen_exit: "Thoát toàn màn hình",
  marker_missing: "Điểm giám sát không còn hiển thị",
  copy_attempt: "Thao tác sao chép trong vùng câu hỏi",
};

export default function ResultsPage() {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState("");
  const [classFilter, setClassFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [reviewOpen, setReviewOpen] = useState(false);
  const [reviewLoading, setReviewLoading] = useState(false);
  const [review, setReview] = useState(null);
  const [reviewSaving, setReviewSaving] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get("/results/");
      setRows(Array.isArray(response.data?.data) ? response.data.data : []);
    } catch (error) {
      message.error(getError(error));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const classOptions = useMemo(() => {
    const names = [...new Set(rows.flatMap((row) => row.class_names || []))];
    return [{ value: "all", label: "Tất cả lớp" }, ...names.map((name) => ({ value: name, label: name }))];
  }, [rows]);

  const filtered = useMemo(() => rows.filter((row) => {
    const text = `${row.student_name || ""} ${row.student_id || ""} ${row.assignment_title || ""}`.toLowerCase();
    const classMatch = classFilter === "all" || (row.class_names || []).includes(classFilter);
    const statusMatch = statusFilter === "all" || row.status === statusFilter;
    return text.includes(search.toLowerCase()) && classMatch && statusMatch;
  }), [rows, search, classFilter, statusFilter]);

  const submitted = rows.filter((row) => ["submitted", "expired"].includes(row.status) && row.total_score !== null && row.total_score !== undefined);
  const average = submitted.length ? submitted.reduce((sum, row) => sum + Number(row.total_score || 0), 0) / submitted.length : 0;
  const studentCount = new Set(rows.map((row) => row.student_id)).size;

  const openReview = async (row) => {
    if (!row.attempt_id || !["submitted", "expired"].includes(row.status)) return;
    setReviewOpen(true);
    setReviewLoading(true);
    try {
      const response = await api.get(`/results/attempts/${row.attempt_id}`);
      setReview(response.data?.data || null);
    } catch (error) {
      message.error(getError(error));
      setReviewOpen(false);
    } finally {
      setReviewLoading(false);
    }
  };

  const markMonitoringReviewed = async () => {
    if (!review?.attempt?.id) return;
    setReviewSaving(true);
    try {
      await api.post(`/results/attempts/${review.attempt.id}/monitoring/review`);
      const response = await api.get(`/results/attempts/${review.attempt.id}`);
      setReview(response.data?.data || null);
      message.success("Đã đánh dấu báo cáo giám sát đã xem.");
    } catch (error) {
      message.error(getError(error));
    } finally {
      setReviewSaving(false);
    }
  };

  const columns = [
    {
      title: "Học sinh", key: "student",
      render: (_, row) => <Space direction="vertical" size={0}><Text strong>{row.student_name}</Text><Text type="secondary">{row.student_id}</Text></Space>,
    },
    { title: "Lớp", key: "class", render: (_, row) => (row.class_names || []).join(", ") || "—" },
    { title: "Bài tập", dataIndex: "assignment_title", key: "assignment" },
    {
      title: "Điểm", key: "score",
      render: (_, row) => row.total_score === null || row.total_score === undefined
        ? <Text type="secondary">—</Text>
        : <Text strong>{Number(row.total_score).toFixed(2)}/{row.max_score ?? 10}</Text>,
      sorter: (a, b) => Number(a.total_score || 0) - Number(b.total_score || 0),
    },
    {
      title: "Trạng thái", dataIndex: "status", key: "status",
      render: (value) => <Tag color={value === "submitted" ? "success" : value === "expired" ? "warning" : value === "in_progress" ? "processing" : "default"}>{statusLabels[value] || value}</Tag>,
    },
    {
      title: "Thời gian nộp", dataIndex: "submitted_at", key: "submitted_at",
      render: (value) => value ? dayjs(value).format("DD/MM/YYYY HH:mm") : "—",
    },
    {
      title: "Bài làm", key: "review",
      render: (_, row) => <Button type="link" icon={<EyeOutlined />} disabled={!row.attempt_id || !["submitted", "expired"].includes(row.status)} onClick={() => openReview(row)}>Xem</Button>,
    },
  ];

  const reviewColumns = [
    { title: "Câu", dataIndex: "order_index", key: "index", render: (v) => Number(v) + 1, width: 65 },
    { title: "Nội dung", key: "question", render: (_, row) => <Paragraph style={{ margin: 0 }}>{row.question?.content || "—"}</Paragraph> },
    { title: "Trả lời", key: "student_answer", render: (_, row) => <Text>{typeof row.student_answer === "object" ? JSON.stringify(row.student_answer) : row.student_answer || "Chưa trả lời"}</Text> },
    { title: "Đáp án", key: "key", render: (_, row) => {
      const key = row.answer_key || {};
      const accepted = Array.isArray(key.accepted_answers)
        ? key.accepted_answers.join(", ")
        : String(key.accepted_answers || "");
      const answer = key.correct_answer || accepted || ["a","b","c","d"].map((k) => `${k.toUpperCase()}: ${key[`answer_${k}`] === true ? "Đúng" : key[`answer_${k}`] === false ? "Sai" : "—"}`).join(" / ");
      return <Text type="success">{answer}</Text>;
    }},
    { title: "Điểm", key: "score", render: (_, row) => `${row.earned_score ?? 0}/${row.score ?? 0}` },
  ];

  return (
    <div>
      <Row justify="space-between" align="middle" gutter={[12, 12]} style={{ marginBottom: 20 }}>
        <Col><Title level={2}>Kết quả học tập</Title><Text type="secondary">Dữ liệu điểm và trạng thái được lấy trực tiếp từ hệ thống.</Text></Col>
        <Col><Button icon={<ReloadOutlined />} onClick={load}>Tải lại</Button></Col>
      </Row>
      <Row gutter={[16, 16]} style={{ marginBottom: 20 }}>
        <Col xs={24} sm={8}><Card><Statistic title="Lượt đã chấm" value={submitted.length} prefix={<CheckCircleOutlined />} /></Card></Col>
        <Col xs={24} sm={8}><Card><Statistic title="Điểm trung bình" value={average} precision={2} suffix="/10" prefix={<TrophyOutlined />} /></Card></Col>
        <Col xs={24} sm={8}><Card><Statistic title="Học sinh" value={studentCount} prefix={<TeamOutlined />} /></Card></Col>
      </Row>
      <Card title="Danh sách kết quả">
        <Row gutter={[12, 12]} style={{ marginBottom: 16 }}>
          <Col xs={24} md={10}><Input prefix={<SearchOutlined />} placeholder="Tìm học sinh hoặc bài tập..." value={search} onChange={(e) => setSearch(e.target.value)} allowClear /></Col>
          <Col xs={12} md={7}><Select style={{ width: "100%" }} value={classFilter} onChange={setClassFilter} options={classOptions} /></Col>
          <Col xs={12} md={7}><Select style={{ width: "100%" }} value={statusFilter} onChange={setStatusFilter} options={[
            { value: "all", label: "Tất cả trạng thái" },
            ...Object.entries(statusLabels).map(([value, label]) => ({ value, label })),
          ]} /></Col>
        </Row>
        {loading ? <div style={{ textAlign: "center", padding: 32 }}><Spin /></div> : (
          <Table rowKey="id" columns={columns} dataSource={filtered} scroll={{ x: 1050 }} pagination={{ pageSize: 8 }}
            locale={{ emptyText: <Empty description="Chưa có dữ liệu kết quả" /> }} />
        )}
      </Card>

      <Modal title="Chi tiết bài làm" open={reviewOpen} onCancel={() => { setReviewOpen(false); setReview(null); }}
        footer={<Button onClick={() => setReviewOpen(false)}>Đóng</Button>} width={1000} destroyOnHidden>
        {reviewLoading ? <div style={{ textAlign: "center", padding: 32 }}><Spin /></div> : review ? (
          <>
            <Descriptions column={{ xs: 1, sm: 2 }} bordered size="small" style={{ marginBottom: 16 }}>
              <Descriptions.Item label="Học sinh">{review.attempt?.student_name}</Descriptions.Item>
              <Descriptions.Item label="Bài tập">{review.assignment?.title}</Descriptions.Item>
              <Descriptions.Item label="Điểm">{review.attempt?.total_score ?? "—"}/10</Descriptions.Item>
              <Descriptions.Item label="Trạng thái">{statusLabels[review.attempt?.status] || review.attempt?.status}</Descriptions.Item>
            </Descriptions>
            <Table rowKey="question_id" columns={reviewColumns} dataSource={review.questions || []} pagination={false} scroll={{ x: 850 }} />
            <div style={{ marginTop: 24 }}>
              <Space style={{ width: "100%", justifyContent: "space-between", marginBottom: 12 }} wrap>
                <Title level={4} style={{ margin: 0 }}>Báo cáo giám sát</Title>
                {(review.monitoring?.events || []).some((event) => !event.reviewed) && (
                  <Button type="primary" loading={reviewSaving} onClick={markMonitoringReviewed}>Đánh dấu đã xem</Button>
                )}
              </Space>
              <Alert type="info" showIcon style={{ marginBottom: 12 }}
                message="Các mục dưới đây là sự kiện kỹ thuật được ghi nhận, không tự động kết luận học sinh gian lận hoặc ảnh hưởng điểm số." />
              {(review.monitoring?.events || []).length ? (
                <Table rowKey={(event) => event.id || event.event_id}
                  dataSource={review.monitoring.events} pagination={{ pageSize: 5 }} size="small"
                  scroll={{ x: 650 }} columns={[
                    { title: "Sự kiện", dataIndex: "event_type", key: "event_type", render: (value) => eventLabels[value] || value },
                    { title: "Thời điểm", dataIndex: "occurred_at", key: "occurred_at", render: (value) => value ? dayjs(value).format("DD/MM/YYYY HH:mm:ss") : "—" },
                    { title: "Chi tiết", dataIndex: "details", key: "details", render: (value) => value?.marker ? `Điểm ${value.marker}` : value?.source || "—" },
                    { title: "Xem xét", dataIndex: "reviewed", key: "reviewed", render: (value) => <Tag color={value ? "success" : "warning"}>{value ? "Đã xem" : "Chưa xem"}</Tag> },
                  ]} />
              ) : <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Chưa ghi nhận sự kiện giám sát" />}
            </div>
          </>
        ) : <Empty description="Không có dữ liệu bài làm" />}
      </Modal>
    </div>
  );
}
