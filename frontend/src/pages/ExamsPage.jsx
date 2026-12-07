
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Alert,
  Button,
  Card,
  Col,
  Descriptions,
  Empty,
  Form,
  Input,
  InputNumber,
  message,
  Modal,
  Popconfirm,
  Row,
  Select,
  Space,
  Spin,
  Statistic,
  Table,
  Tag,
  Typography,
} from "antd";

import {
  PlusOutlined,
  ReloadOutlined,
  EyeOutlined,
  DeleteOutlined,
  EditOutlined,
  SendOutlined,
  FileTextOutlined,
  ClockCircleOutlined,
  QuestionCircleOutlined,
  ArrowUpOutlined,
  ArrowDownOutlined,
  PlusCircleOutlined,
  BookOutlined,
} from "@ant-design/icons";

import api from "../services/api";
import { useNavigate } from "react-router-dom";

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;

const DIFFICULTY_OPTIONS = [
  { label: "Dễ", value: "easy" },
  { label: "Trung bình", value: "medium" },
  { label: "Khó", value: "hard" },
];

const QUESTION_TYPE_LABELS = {
  multiple_choice: "Trắc nghiệm",
  true_false: "Đúng / Sai",
  short_answer: "Trả lời ngắn",
};

const getId = (item) => item?.id || item?._id || "";

const getErrorMessage = (error, fallback) => {
  const detail = error?.response?.data?.detail;

  if (typeof detail === "string") return detail;

  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(", ");
  }

  return error?.response?.data?.message || error?.message || fallback;
};

const formatDate = (value) => {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "—";

  return date.toLocaleString("vi-VN");
};

const getQuestionContent = (question) =>
  question?.content ||
  question?.question_text ||
  question?.text ||
  question?.title ||
  "Không có nội dung câu hỏi";

const getExamQuestion = (item) => item?.question || item || {};

function ExamsPage() {
  const navigate = useNavigate();
  const [form] = Form.useForm();
  const [editForm] = Form.useForm();

  const [exams, setExams] = useState([]);
  const [questionBank, setQuestionBank] = useState([]);

  const [loading, setLoading] = useState(false);
  const [creating, setCreating] = useState(false);
  const [saving, setSaving] = useState(false);

  const [createOpen, setCreateOpen] = useState(false);
  const [detailOpen, setDetailOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);

  const [selectedExam, setSelectedExam] = useState(null);
  const [examQuestions, setExamQuestions] = useState([]);

  const [detailLoading, setDetailLoading] = useState(false);
  const [selectedQuestionId, setSelectedQuestionId] = useState();

  const [searchText, setSearchText] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");

  // =========================
  // LOAD EXAMS
  // =========================

  const loadExams = useCallback(async () => {
    setLoading(true);

    try {
      const response = await api.get("/exams/");
      const data = response.data?.data || [];

      setExams(Array.isArray(data) ? data : []);
    } catch (error) {
      message.error(
        getErrorMessage(error, "Không thể tải danh sách đề thi")
      );
    } finally {
      setLoading(false);
    }
  }, []);

  // =========================
  // LOAD QUESTION BANK
  // =========================

  const loadQuestionBank = useCallback(async () => {
    try {
      const response = await api.get("/questions/");
      const data = response.data?.data || [];

      setQuestionBank(Array.isArray(data) ? data : []);
    } catch (error) {
      message.error(
        getErrorMessage(error, "Không thể tải ngân hàng câu hỏi")
      );
    }
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadExams();
      void loadQuestionBank();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadExams, loadQuestionBank]);

  // =========================
  // FILTER EXAMS
  // =========================

  const filteredExams = useMemo(() => {
    return exams.filter((exam) => {
      const matchesSearch = (exam.title || "")
        .toLowerCase()
        .includes(searchText.toLowerCase());

      const matchesStatus =
        statusFilter === "all" || exam.status === statusFilter;

      return matchesSearch && matchesStatus;
    });
  }, [exams, searchText, statusFilter]);

  // =========================
  // AVAILABLE TOPICS
  // =========================

  const availableTopics = useMemo(() => {
    const topics = questionBank
      .map((question) => question.topic)
      .filter(Boolean);

    return [...new Set(topics)].map((topic) => ({
      label: topic,
      value: topic,
    }));
  }, [questionBank]);

  const selectedGrade = Form.useWatch("grade", form);

  // =========================
  // AVAILABLE QUESTIONS
  // =========================

  const availableQuestions = useMemo(() => {
    if (!selectedExam) return [];

    const existingIds = examQuestions.map(
      (item) =>
        item.question_id || getId(getExamQuestion(item))
    );

    return questionBank.filter((question) => {
      const questionId = getId(question);

      return (
        questionId &&
        !existingIds.includes(questionId) &&
        Number(question.grade) === Number(selectedExam.grade)
      );
    });
  }, [questionBank, examQuestions, selectedExam]);

  // =========================
  // OPEN EXAM DETAIL
  // FIX: SUPPORT DIRECT API RESPONSE
  // =========================

  const openExamDetail = async (examId) => {
    if (!examId) {
      message.error("Không tìm thấy ID đề thi");
      return;
    }

    setDetailOpen(true);
    setDetailLoading(true);
    setSelectedExam(null);
    setExamQuestions([]);
    setSelectedQuestionId(undefined);

    try {
      const response = await api.get(`/exams/${examId}`);

      const result = response.data;

      // API có thể trả về:
      // 1. { title, questions: [...] }
      // 2. { exam: {...}, questions: [...] }
      // 3. { data: { exam: {...}, questions: [...] } }

      const payload = result?.data ?? result;

      const exam = payload?.exam ?? payload;

      const questions =
        payload?.questions ??
        exam?.questions ??
        [];

      if (!exam || !(exam.id || exam._id)) {
        throw new Error(
          "Dữ liệu chi tiết đề thi không hợp lệ"
        );
      }

      setSelectedExam(exam);

      setExamQuestions(
        Array.isArray(questions) ? questions : []
      );
    } catch (error) {
      message.error(
        getErrorMessage(error, "Không thể tải chi tiết đề thi")
      );

      setDetailOpen(false);
      setSelectedExam(null);
      setExamQuestions([]);
    } finally {
      setDetailLoading(false);
    }
  };

  // =========================
  // CREATE EXAM
  // =========================

  const handleCreateExam = async (values) => {
    const totalQuestions =
      (values.multiple_choice_count || 0) +
      (values.true_false_count || 0) +
      (values.short_answer_count || 0);

    if (totalQuestions <= 0) {
      message.warning("Vui lòng chọn ít nhất một câu hỏi");
      return;
    }

    setCreating(true);

    try {
      const payload = {
        title: values.title.trim(),
        description: values.description || "",
        grade: values.grade,
        duration: values.duration,
        multiple_choice_count:
          values.multiple_choice_count || 0,
        true_false_count:
          values.true_false_count || 0,
        short_answer_count:
          values.short_answer_count || 0,
        topics: values.topics || [],
        difficulties: values.difficulties || [],
      };

      const response = await api.post("/exams/", payload);

      message.success("Tạo đề thi thành công!");

      setCreateOpen(false);
      form.resetFields();

      await loadExams();

      const createdExam =
        response.data?.exam ??
        response.data?.data?.exam ??
        response.data?.data ??
        response.data;

      const createdExamId = getId(createdExam);

      if (createdExamId) {
        await openExamDetail(createdExamId);
      }
    } catch (error) {
      message.error(
        getErrorMessage(error, "Không thể tạo đề thi")
      );
    } finally {
      setCreating(false);
    }
  };

  // =========================
  // UPDATE EXAM
  // =========================

  const handleUpdateExam = async (values) => {
    if (!selectedExam) return;

    setSaving(true);

    try {
      await api.put(`/exams/${getId(selectedExam)}`, {
        title: values.title.trim(),
        description: values.description || "",
        duration: values.duration,
      });

      message.success("Cập nhật đề thi thành công!");

      setEditOpen(false);

      await loadExams();
      await openExamDetail(getId(selectedExam));
    } catch (error) {
      message.error(
        getErrorMessage(error, "Không thể cập nhật đề thi")
      );
    } finally {
      setSaving(false);
    }
  };

  const openEditModal = () => {
    if (!selectedExam) return;

    editForm.setFieldsValue({
      title: selectedExam.title,
      description: selectedExam.description,
      duration: selectedExam.duration,
    });

    setEditOpen(true);
  };

  // =========================
  // ADD QUESTION
  // =========================

  const handleAddQuestion = async () => {
    if (!selectedExam || !selectedQuestionId) {
      message.warning("Vui lòng chọn câu hỏi");
      return;
    }

    setSaving(true);

    try {
      await api.post(
        `/exams/${getId(selectedExam)}/questions`,
        {
          question_id: selectedQuestionId,
        }
      );

      message.success("Đã thêm câu hỏi vào đề thi");

      setSelectedQuestionId(undefined);

      await loadExams();
      await openExamDetail(getId(selectedExam));
    } catch (error) {
      message.error(
        getErrorMessage(error, "Không thể thêm câu hỏi")
      );
    } finally {
      setSaving(false);
    }
  };

  // =========================
  // REMOVE QUESTION
  // =========================

  const handleRemoveQuestion = async (questionId) => {
    if (!selectedExam || !questionId) return;

    setSaving(true);

    try {
      await api.delete(
        `/exams/${getId(selectedExam)}/questions/${questionId}`
      );

      message.success("Đã xóa câu hỏi khỏi đề thi");

      await loadExams();
      await openExamDetail(getId(selectedExam));
    } catch (error) {
      message.error(
        getErrorMessage(error, "Không thể xóa câu hỏi")
      );
    } finally {
      setSaving(false);
    }
  };

  // =========================
  // REORDER QUESTIONS
  // =========================

  const handleReorder = async (index, direction) => {
    if (!selectedExam) return;

    const nextQuestions = [...examQuestions];

    const targetIndex = index + direction;

    if (
      targetIndex < 0 ||
      targetIndex >= nextQuestions.length
    ) {
      return;
    }

    [
      nextQuestions[index],
      nextQuestions[targetIndex],
    ] = [
      nextQuestions[targetIndex],
      nextQuestions[index],
    ];

    const questionIds = nextQuestions.map(
      (item) =>
        item.question_id || getId(getExamQuestion(item))
    );

    if (questionIds.some((id) => !id)) {
      message.error(
        "Không thể xác định ID của một hoặc nhiều câu hỏi"
      );
      return;
    }

    setSaving(true);

    try {
      await api.put(
        `/exams/${getId(selectedExam)}/questions/reorder`,
        {
          question_ids: questionIds,
        }
      );

      message.success("Đã cập nhật thứ tự câu hỏi");

      await openExamDetail(getId(selectedExam));
      await loadExams();
    } catch (error) {
      message.error(
        getErrorMessage(error, "Không thể sắp xếp câu hỏi")
      );
    } finally {
      setSaving(false);
    }
  };

  // =========================
  // PUBLISH EXAM
  // =========================

  const handlePublishExam = async () => {
    if (!selectedExam) return;

    if (examQuestions.length === 0) {
      message.warning(
        "Không thể xuất bản đề thi chưa có câu hỏi"
      );
      return;
    }

    setSaving(true);

    try {
      await api.post(
        `/exams/${getId(selectedExam)}/publish`
      );

      message.success("Xuất bản đề thi thành công!");

      await loadExams();
      await openExamDetail(getId(selectedExam));
    } catch (error) {
      message.error(
        getErrorMessage(error, "Không thể xuất bản đề thi")
      );
    } finally {
      setSaving(false);
    }
  };

  // =========================
  // DELETE EXAM
  // =========================

  const handleDeleteExam = async (examId) => {
    try {
      await api.delete(`/exams/${examId}`);

      message.success("Đã xóa đề thi");

      setDetailOpen(false);
      setSelectedExam(null);
      setExamQuestions([]);

      await loadExams();
    } catch (error) {
      message.error(
        getErrorMessage(error, "Không thể xóa đề thi")
      );
    }
  };

  // =========================
  // EXAM TABLE COLUMNS
  // =========================

  const columns = [
    {
      title: "Tên đề thi",
      dataIndex: "title",
      key: "title",
      render: (title, record) => (
        <Space direction="vertical" size={2}>
          <Text strong>{title}</Text>

          <Text type="secondary" style={{ fontSize: 12 }}>
            Khối {record.grade}
          </Text>
        </Space>
      ),
    },
    {
      title: "Số câu",
      dataIndex: "question_count",
      key: "question_count",
      align: "center",
      render: (value) => value ?? 0,
    },
    {
      title: "Thời gian",
      dataIndex: "duration",
      key: "duration",
      align: "center",
      render: (value) => `${value} phút`,
    },
    {
      title: "Tổng điểm",
      dataIndex: "total_score",
      key: "total_score",
      align: "center",
      render: (value) => (
        <Text strong>{value ?? 10}/10</Text>
      ),
    },
    {
      title: "Ngày tạo",
      dataIndex: "created_at",
      key: "created_at",
      render: formatDate,
    },
    {
      title: "Trạng thái",
      dataIndex: "status",
      key: "status",
      render: (status) =>
        status === "published" ? (
          <Tag color="success">Đã xuất bản</Tag>
        ) : (
          <Tag color="processing">Bản nháp</Tag>
        ),
    },
    {
      title: "Thao tác",
      key: "actions",
      align: "center",
      render: (_, record) => (
        <Space>
          <Button
            type="text"
            icon={<EyeOutlined />}
            title="Xem chi tiết"
            onClick={() => openExamDetail(getId(record))}
          />

          {record.status === "draft" && (
            <Popconfirm
              title="Xóa đề thi này?"
              description="Thao tác này không thể hoàn tác."
              onConfirm={() =>
                handleDeleteExam(getId(record))
              }
              okText="Xóa"
              cancelText="Hủy"
            >
              <Button
                type="text"
                danger
                icon={<DeleteOutlined />}
                title="Xóa đề thi"
              />
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ];

  // =========================
  // QUESTION TABLE COLUMNS
  // FIX: TYPE AND SCORE FIELDS
  // =========================

  const questionColumns = [
    {
      title: "STT",
      width: 65,
      align: "center",
      render: (_, __, index) => index + 1,
    },
    {
      title: "Nội dung câu hỏi",
      key: "content",
      render: (_, item) => {
        const question = getExamQuestion(item);

        const questionType =
          question.type ||
          question.question_type;

        const questionScore =
          item.score ??
          item.max_score ??
          question.max_score ??
          0;

        return (
          <Space direction="vertical" size={4}>
            <Text>
              {getQuestionContent(question)}
            </Text>

            <Space wrap>
              <Tag>
                {QUESTION_TYPE_LABELS[questionType] ||
                  questionType ||
                  "Câu hỏi"}
              </Tag>

              <Text
                type="secondary"
                style={{ fontSize: 12 }}
              >
                {questionScore} điểm
              </Text>
            </Space>
          </Space>
        );
      },
    },
    {
      title: "Thao tác",
      key: "actions",
      width: 140,
      align: "center",
      render: (_, item, index) => {
        const questionId =
          item.question_id ||
          getId(getExamQuestion(item));

        return (
          <Space size={0}>
            {selectedExam?.status === "draft" && (
              <>
                <Button
                  type="text"
                  icon={<ArrowUpOutlined />}
                  disabled={index === 0 || saving}
                  onClick={() =>
                    handleReorder(index, -1)
                  }
                  title="Di chuyển lên"
                />

                <Button
                  type="text"
                  icon={<ArrowDownOutlined />}
                  disabled={
                    index === examQuestions.length - 1 ||
                    saving
                  }
                  onClick={() =>
                    handleReorder(index, 1)
                  }
                  title="Di chuyển xuống"
                />

                <Popconfirm
                  title="Xóa câu hỏi khỏi đề?"
                  onConfirm={() =>
                    handleRemoveQuestion(questionId)
                  }
                  okText="Xóa"
                  cancelText="Hủy"
                >
                  <Button
                    type="text"
                    danger
                    icon={<DeleteOutlined />}
                    disabled={saving}
                    title="Xóa câu hỏi"
                  />
                </Popconfirm>
              </>
            )}
          </Space>
        );
      },
    },
  ];

  // =========================
  // STATISTICS
  // =========================

  const publishedCount = exams.filter(
    (exam) => exam.status === "published"
  ).length;

  const draftCount = exams.filter(
    (exam) => exam.status === "draft"
  ).length;

  // =========================
  // RENDER
  // =========================

  return (
    <div>
      {/* HEADER */}

      <Row
        justify="space-between"
        align="middle"
        gutter={[16, 16]}
        style={{ marginBottom: 24 }}
      >
        <Col>
          <Title level={3} style={{ marginBottom: 4 }}>
            Quản lý đề thi
          </Title>

          <Paragraph
            type="secondary"
            style={{ marginBottom: 0 }}
          >
            Tạo, chỉnh sửa và xuất bản đề thi Toán từ ngân
            hàng câu hỏi.
          </Paragraph>
        </Col>

        <Col>
          <Space wrap>
            <Button
              icon={<BookOutlined />}
              onClick={() => navigate("/questions/review")}
            >
              Ngân hàng câu hỏi
            </Button>
            <Button
              icon={<ReloadOutlined />}
              onClick={loadExams}
              loading={loading}
            >
              Làm mới
            </Button>

            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => setCreateOpen(true)}
            >
              Tạo đề thi
            </Button>
          </Space>
        </Col>
      </Row>

      {/* STATISTICS */}

      <Row
        gutter={[16, 16]}
        style={{ marginBottom: 24 }}
      >
        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Tổng số đề thi"
              value={exams.length}
              prefix={<FileTextOutlined />}
            />
          </Card>
        </Col>

        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Bản nháp"
              value={draftCount}
              prefix={<EditOutlined />}
            />
          </Card>
        </Col>

        <Col xs={24} sm={8}>
          <Card>
            <Statistic
              title="Đã xuất bản"
              value={publishedCount}
              prefix={<SendOutlined />}
            />
          </Card>
        </Col>
      </Row>

      {/* EXAM LIST */}

      <Card title="Danh sách đề thi">
        <Row
          gutter={[12, 12]}
          style={{ marginBottom: 20 }}
        >
          <Col xs={24} md={12}>
            <Input
              allowClear
              placeholder="Tìm kiếm theo tên đề thi..."
              value={searchText}
              onChange={(event) =>
                setSearchText(event.target.value)
              }
            />
          </Col>

          <Col xs={24} md={6}>
            <Select
              style={{ width: "100%" }}
              value={statusFilter}
              onChange={setStatusFilter}
              options={[
                {
                  label: "Tất cả trạng thái",
                  value: "all",
                },
                {
                  label: "Bản nháp",
                  value: "draft",
                },
                {
                  label: "Đã xuất bản",
                  value: "published",
                },
              ]}
            />
          </Col>
        </Row>

        <Table
          columns={columns}
          dataSource={filteredExams}
          rowKey={(record) => getId(record)}
          loading={loading}
          scroll={{ x: 900 }}
          pagination={{
            pageSize: 8,
            showSizeChanger: true,
            showTotal: (total) =>
              `Tổng ${total} đề thi`,
          }}
          locale={{
            emptyText: (
              <Empty description="Chưa có đề thi nào. Hãy tạo đề thi đầu tiên." />
            ),
          }}
        />
      </Card>

      {/* CREATE EXAM */}

      <Modal
        title="Tạo đề thi mới"
        open={createOpen}
        onCancel={() => {
          setCreateOpen(false);
          form.resetFields();
        }}
        onOk={() => form.submit()}
        confirmLoading={creating}
        okText="Tạo đề thi"
        cancelText="Hủy"
        width={720}
        destroyOnHidden
      >
        <Alert
          type="info"
          showIcon
          style={{ marginBottom: 20 }}
          message="Hệ thống sẽ tự động chọn câu hỏi ngẫu nhiên"
          description="Đề thi được tạo từ ngân hàng câu hỏi. Tổng điểm sau khi đồng bộ luôn là 10."
        />

        <Form
          form={form}
          layout="vertical"
          onFinish={handleCreateExam}
          initialValues={{
            grade: 12,
            duration: 45,
            multiple_choice_count: 10,
            true_false_count: 2,
            short_answer_count: 2,
            topics: [],
            difficulties: [],
          }}
        >
          <Form.Item
            label="Tên đề thi"
            name="title"
            rules={[
              {
                required: true,
                message: "Vui lòng nhập tên đề thi",
              },
              {
                min: 3,
                message: "Tên đề thi tối thiểu 3 ký tự",
              },
            ]}
          >
            <Input placeholder="Ví dụ: Đề kiểm tra Toán học kỳ I" />
          </Form.Item>

          <Form.Item
            label="Mô tả"
            name="description"
          >
            <TextArea
              rows={3}
              placeholder="Nhập mô tả cho đề thi..."
            />
          </Form.Item>

          <Row gutter={16}>
            <Col xs={24} sm={12}>
              <Form.Item
                label="Khối lớp"
                name="grade"
                rules={[
                  {
                    required: true,
                    message: "Chọn khối lớp",
                  },
                ]}
              >
                <Select
                  options={Array.from(
                    { length: 12 },
                    (_, index) => ({
                      label: `Khối ${index + 1}`,
                      value: index + 1,
                    })
                  )}
                />
              </Form.Item>
            </Col>

            <Col xs={24} sm={12}>
              <Form.Item
                label="Thời gian (phút)"
                name="duration"
                rules={[
                  {
                    required: true,
                    message: "Nhập thời gian",
                  },
                ]}
              >
                <InputNumber
                  min={1}
                  max={300}
                  style={{ width: "100%" }}
                />
              </Form.Item>
            </Col>
          </Row>

          <Card
            size="small"
            title="Số lượng câu hỏi"
            style={{ marginBottom: 20 }}
          >
            <Row gutter={16}>
              <Col xs={24} sm={8}>
                <Form.Item
                  label="Trắc nghiệm"
                  name="multiple_choice_count"
                >
                  <InputNumber
                    min={0}
                    max={100}
                    style={{ width: "100%" }}
                  />
                </Form.Item>
              </Col>

              <Col xs={24} sm={8}>
                <Form.Item
                  label="Đúng / Sai"
                  name="true_false_count"
                >
                  <InputNumber
                    min={0}
                    max={100}
                    style={{ width: "100%" }}
                  />
                </Form.Item>
              </Col>

              <Col xs={24} sm={8}>
                <Form.Item
                  label="Trả lời ngắn"
                  name="short_answer_count"
                >
                  <InputNumber
                    min={0}
                    max={100}
                    style={{ width: "100%" }}
                  />
                </Form.Item>
              </Col>
            </Row>
          </Card>

          <Form.Item
            label="Chủ đề (không bắt buộc)"
            name="topics"
          >
            <Select
              mode="multiple"
              allowClear
              placeholder="Chọn chủ đề muốn đưa vào đề"
              options={availableTopics}
              notFoundContent="Chưa có chủ đề trong ngân hàng câu hỏi"
            />
          </Form.Item>

          <Form.Item
            label="Mức độ khó (không bắt buộc)"
            name="difficulties"
          >
            <Select
              mode="multiple"
              allowClear
              placeholder="Chọn mức độ câu hỏi"
              options={DIFFICULTY_OPTIONS}
            />
          </Form.Item>

          {selectedGrade && (
            <Text type="secondary">
              Đang chọn khối {selectedGrade}. Số câu thực tế
              phụ thuộc vào ngân hàng câu hỏi phù hợp.
            </Text>
          )}
        </Form>
      </Modal>

      {/* EXAM DETAIL */}

      <Modal
        title={
          <Space>
            <BookOutlined />
            Chi tiết đề thi
          </Space>
        }
        open={detailOpen}
        onCancel={() => {
          setDetailOpen(false);
          setSelectedExam(null);
          setExamQuestions([]);
        }}
        footer={null}
        width={950}
        destroyOnHidden
      >
        {detailLoading ? (
          <div
            style={{
              textAlign: "center",
              padding: 60,
            }}
          >
            <Spin size="large" />

            <div style={{ marginTop: 12 }}>
              <Text type="secondary">
                Đang tải dữ liệu đề thi...
              </Text>
            </div>
          </div>
        ) : selectedExam ? (
          <Spin spinning={saving}>
            <Space
              direction="vertical"
              size="large"
              style={{ width: "100%" }}
            >
              <Row
                justify="space-between"
                align="middle"
                gutter={[12, 12]}
              >
                <Col>
                  <Title
                    level={4}
                    style={{ marginBottom: 4 }}
                  >
                    {selectedExam.title}
                  </Title>

                  <Text type="secondary">
                    {selectedExam.description ||
                      "Chưa có mô tả"}
                  </Text>
                </Col>

                <Col>
                  {selectedExam.status === "published" ? (
                    <Tag color="success">
                      Đã xuất bản
                    </Tag>
                  ) : (
                    <Tag color="processing">
                      Bản nháp
                    </Tag>
                  )}
                </Col>
              </Row>

              <Descriptions
                bordered
                size="small"
                column={2}
              >
                <Descriptions.Item label="Khối lớp">
                  Khối {selectedExam.grade}
                </Descriptions.Item>

                <Descriptions.Item label="Thời gian">
                  <ClockCircleOutlined />{" "}
                  {selectedExam.duration} phút
                </Descriptions.Item>

                <Descriptions.Item label="Số câu hỏi">
                  {examQuestions.length}
                </Descriptions.Item>

                <Descriptions.Item label="Tổng điểm">
                  <Text strong>
                    {selectedExam.total_score ?? 10}/10
                  </Text>
                </Descriptions.Item>

                <Descriptions.Item label="Ngày tạo">
                  {formatDate(selectedExam.created_at)}
                </Descriptions.Item>

                <Descriptions.Item label="Ngày xuất bản">
                  {formatDate(selectedExam.published_at)}
                </Descriptions.Item>
              </Descriptions>

              {/* DRAFT ACTIONS */}

              {selectedExam.status === "draft" && (
                <Card
                  size="small"
                  title="Chỉnh sửa thông tin đề thi"
                >
                  <Space wrap>
                    <Button
                      icon={<EditOutlined />}
                      onClick={openEditModal}
                    >
                      Sửa thông tin
                    </Button>

                    <Popconfirm
                      title="Xuất bản đề thi?"
                      description="Sau khi xuất bản, đề thi sẽ không thể chỉnh sửa."
                      onConfirm={handlePublishExam}
                      okText="Xuất bản"
                      cancelText="Hủy"
                    >
                      <Button
                        type="primary"
                        icon={<SendOutlined />}
                        disabled={examQuestions.length === 0}
                      >
                        Xuất bản đề thi
                      </Button>
                    </Popconfirm>

                    <Popconfirm
                      title="Xóa đề thi này?"
                      description="Không thể hoàn tác sau khi xóa."
                      onConfirm={() =>
                        handleDeleteExam(getId(selectedExam))
                      }
                      okText="Xóa"
                      cancelText="Hủy"
                    >
                      <Button
                        danger
                        icon={<DeleteOutlined />}
                      >
                        Xóa đề thi
                      </Button>
                    </Popconfirm>
                  </Space>
                </Card>
              )}

              {/* QUESTION LIST */}

              <div>
                <Row
                  justify="space-between"
                  align="middle"
                  style={{ marginBottom: 12 }}
                >
                  <Col>
                    <Title
                      level={5}
                      style={{ margin: 0 }}
                    >
                      <QuestionCircleOutlined />{" "}
                      Danh sách câu hỏi
                    </Title>
                  </Col>

                  <Col>
                    <Text type="secondary">
                      {examQuestions.length} câu hỏi
                    </Text>
                  </Col>
                </Row>

                {/* ADD QUESTION */}

                {selectedExam.status === "draft" && (
                  <Card
                    size="small"
                    style={{ marginBottom: 16 }}
                    title="Thêm câu hỏi từ ngân hàng"
                  >
                    <Space.Compact
                      style={{ width: "100%" }}
                    >
                      <Select
                        showSearch
                        allowClear
                        style={{ flex: 1 }}
                        placeholder="Chọn câu hỏi muốn thêm..."
                        value={selectedQuestionId}
                        onChange={setSelectedQuestionId}
                        optionFilterProp="label"
                        options={availableQuestions.map(
                          (question) => ({
                            label: getQuestionContent(question),
                            value: getId(question),
                          })
                        )}
                        notFoundContent="Không còn câu hỏi phù hợp để thêm"
                      />

                      <Button
                        type="primary"
                        icon={<PlusCircleOutlined />}
                        onClick={handleAddQuestion}
                        disabled={!selectedQuestionId || saving}
                      >
                        Thêm
                      </Button>
                    </Space.Compact>

                    <Text
                      type="secondary"
                      style={{
                        display: "block",
                        marginTop: 8,
                      }}
                    >
                      Chỉ hiển thị câu hỏi thuộc khối{" "}
                      {selectedExam.grade} và chưa có trong đề.
                    </Text>
                  </Card>
                )}

                {/* QUESTION TABLE */}

                <Table
                  columns={questionColumns}
                  dataSource={examQuestions}
                  rowKey={(item) =>
                    item.question_id ||
                    getId(getExamQuestion(item))
                  }
                  pagination={false}
                  scroll={{ x: 650 }}
                  locale={{
                    emptyText: (
                      <Empty description="Đề thi chưa có câu hỏi nào" />
                    ),
                  }}
                />
              </div>

              {/* PUBLISHED NOTICE */}

              {selectedExam.status === "published" && (
                <Alert
                  type="success"
                  showIcon
                  message="Đề thi đã được xuất bản"
                  description="Đề thi đã khóa chỉnh sửa theo quy tắc của hệ thống."
                />
              )}
            </Space>
          </Spin>
        ) : null}
      </Modal>

      {/* EDIT EXAM */}

      <Modal
        title="Chỉnh sửa thông tin đề thi"
        open={editOpen}
        onCancel={() => setEditOpen(false)}
        onOk={() => editForm.submit()}
        confirmLoading={saving}
        okText="Lưu thay đổi"
        cancelText="Hủy"
        destroyOnHidden
      >
        <Form
          form={editForm}
          layout="vertical"
          onFinish={handleUpdateExam}
        >
          <Form.Item
            label="Tên đề thi"
            name="title"
            rules={[
              {
                required: true,
                message: "Vui lòng nhập tên đề thi",
              },
            ]}
          >
            <Input />
          </Form.Item>

          <Form.Item
            label="Mô tả"
            name="description"
          >
            <TextArea rows={3} />
          </Form.Item>

          <Form.Item
            label="Thời gian làm bài (phút)"
            name="duration"
            rules={[
              {
                required: true,
                message: "Vui lòng nhập thời gian",
              },
            ]}
          >
            <InputNumber
              min={1}
              max={300}
              style={{ width: "100%" }}
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}

export default ExamsPage;
