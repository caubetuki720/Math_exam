import { useEffect, useMemo, useState } from "react";
import {
  Button,
  Card,
  Col,
  Descriptions,
  Empty,
  Form,
  Input,
  Modal,
  Row,
  Select,
  Space,
  Spin,
  Tag,
  Typography,
  Popconfirm,
  Upload,
  Divider,
  message,
} from "antd";

import {
  CheckCircleOutlined,
  EditOutlined,
  FileTextOutlined,
  ReloadOutlined,
  SearchOutlined,
  DeleteOutlined,
  UploadOutlined,
} from "@ant-design/icons";

import api from "../services/api";

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;

const TYPE_LABELS = {
  multiple_choice: "Trắc nghiệm",
  true_false: "Đúng / Sai",
  short_answer: "Trả lời ngắn",
};

const DIFFICULTY_LABELS = {
  easy: "Dễ",
  medium: "Trung bình",
  hard: "Khó",
};

function QuestionReviewPage() {
  const [questions, setQuestions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [importOpen, setImportOpen] = useState(false);
  const [importFile, setImportFile] = useState(null);
  const [importing, setImporting] = useState(false);

  const [editingQuestion, setEditingQuestion] = useState(null);
  const [answerKey, setAnswerKey] = useState(null);
  const [searchText, setSearchText] = useState("");
  const [selectedGrade, setSelectedGrade] = useState(null);
  const [selectedType, setSelectedType] = useState(null);
  const [selectedDifficulty, setSelectedDifficulty] = useState(null);

  const [form] = Form.useForm();

  // =====================================
  // LOAD QUESTIONS
  // =====================================

  const fetchQuestions = async () => {
    setLoading(true);

    try {
      const response = await api.get("/questions/");
      const data = response.data?.data;

      if (!Array.isArray(data)) {
        throw new Error("Dữ liệu câu hỏi trả về không hợp lệ!");
      }

      setQuestions(data);
    } catch (error) {
      message.error(
        error.response?.data?.detail ||
        error.message ||
        "Không thể tải danh sách câu hỏi!"
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timer = window.setTimeout(() => { void fetchQuestions(); }, 0);
    return () => window.clearTimeout(timer);
  }, []);

  const handleImportExcel = async () => {
    if (!importFile) {
      message.warning("Vui lòng chọn file .xlsx");
      return;
    }

    const formData = new FormData();
    formData.append("file", importFile);
    setImporting(true);

    try {
      const response = await api.post("/questions/import-excel", formData);
      const importedCount = response.data?.data?.imported_count ?? 0;
      message.success(`Đã nhập thành công ${importedCount} câu hỏi.`);
      setImportOpen(false);
      setImportFile(null);
      await fetchQuestions();
    } catch (error) {
      message.error(
        error.response?.data?.detail ||
        error.message ||
        "Không thể nhập file Excel!"
      );
    } finally {
      setImporting(false);
    }
  };

  // =====================================
  // FILTER
  // =====================================

  const filteredQuestions = useMemo(() => {
    return questions.filter((question) => {
      const keyword = searchText.trim().toLowerCase();

      const matchesSearch =
        !keyword ||
        String(question.content || "").toLowerCase().includes(keyword) ||
        String(question.topic || "").toLowerCase().includes(keyword);

      const matchesGrade =
        selectedGrade === null ||
        Number(question.grade) === selectedGrade;

      const matchesType =
        !selectedType || question.type === selectedType;

      const matchesDifficulty =
        !selectedDifficulty ||
        question.difficulty === selectedDifficulty;

      return (
        matchesSearch &&
        matchesGrade &&
        matchesType &&
        matchesDifficulty
      );
    });
  }, [
    questions,
    searchText,
    selectedGrade,
    selectedType,
    selectedDifficulty,
  ]);

  const multipleChoiceCount = questions.filter(
    (q) => q.type === "multiple_choice"
  ).length;

  const trueFalseCount = questions.filter(
    (q) => q.type === "true_false"
  ).length;

  const shortAnswerCount = questions.filter(
    (q) => q.type === "short_answer"
  ).length;

  // =====================================
  // OPEN EDIT MODAL
  // =====================================

  const handleEdit = async (question) => {
    setEditingQuestion(question);
    setAnswerKey(null);
    form.resetFields();

    try {
      const response = await api.get(
        `/questions/${question.id}/answer-key`
      );

      const key = response.data?.data;

      if (!key) {
        throw new Error("Không tìm thấy dữ liệu đáp án!");
      }

      setAnswerKey(key);

      form.setFieldsValue({
        content: question.content,
        grade: question.grade,
        topic: question.topic,
        difficulty: question.difficulty,

        option_a: question.option_a,
        option_b: question.option_b,
        option_c: question.option_c,
        option_d: question.option_d,

        statement_a: question.statement_a,
        statement_b: question.statement_b,
        statement_c: question.statement_c,
        statement_d: question.statement_d,

        correct_answer: key.correct_answer,

        answer_a: key.answer_a,
        answer_b: key.answer_b,
        answer_c: key.answer_c,
        answer_d: key.answer_d,

        accepted_answers: Array.isArray(key.accepted_answers)
          ? key.accepted_answers.join("; ")
          : key.accepted_answers,
      });
    } catch (error) {
      message.error(
        error.response?.data?.detail ||
        error.message ||
        "Không thể tải đáp án câu hỏi!"
      );

      setEditingQuestion(null);
    }
  };

  // =====================================
  // SAVE QUESTION
  // =====================================

  const handleSave = async () => {
    if (!editingQuestion) return;

    try {
      const values = await form.validateFields();

      const payload = {
        content: values.content,
        grade: values.grade,
        topic: values.topic,
        difficulty: values.difficulty,
      };

      if (editingQuestion.type === "multiple_choice") {
        payload.option_a = values.option_a;
        payload.option_b = values.option_b;
        payload.option_c = values.option_c;
        payload.option_d = values.option_d;
        payload.correct_answer = values.correct_answer;
      }

      if (editingQuestion.type === "true_false") {
        payload.statement_a = values.statement_a;
        payload.statement_b = values.statement_b;
        payload.statement_c = values.statement_c;
        payload.statement_d = values.statement_d;

        payload.answer_a = values.answer_a;
        payload.answer_b = values.answer_b;
        payload.answer_c = values.answer_c;
        payload.answer_d = values.answer_d;
      }

      if (editingQuestion.type === "short_answer") {
        const acceptedAnswers = String(
          values.accepted_answers || ""
        )
          .split(";")
          .map((item) => item.trim())
          .filter(Boolean);

        payload.accepted_answers = acceptedAnswers;
      }

      setSaving(true);

      await api.put(
        `/questions/${editingQuestion.id}`,
        payload
      );

      message.success("Cập nhật câu hỏi thành công!");

      setEditingQuestion(null);
      setAnswerKey(null);

      await fetchQuestions();
    } catch (error) {
      if (error.errorFields) return;

      message.error(
        error.response?.data?.detail ||
        "Không thể cập nhật câu hỏi!"
      );
    } finally {
      setSaving(false);
    }
  };

  // =====================================
  // DELETE QUESTION
  // =====================================

  const handleDelete = async (questionId) => {
    setDeletingId(questionId);

    try {
      await api.delete(`/questions/${questionId}`);

      setQuestions((current) =>
        current.filter((q) => q.id !== questionId)
      );

      message.success("Xóa câu hỏi thành công!");
    } catch (error) {
      message.error(
        error.response?.data?.detail ||
        "Không thể xóa câu hỏi!"
      );
    } finally {
      setDeletingId(null);
    }
  };

  // =====================================
  // RESET FILTERS
  // =====================================

  const handleResetFilters = () => {
    setSearchText("");
    setSelectedGrade(null);
    setSelectedType(null);
    setSelectedDifficulty(null);
  };

  // =====================================
  // RENDER ANSWER KEY
  // =====================================

  const renderAnswerKey = () => {
    if (!answerKey || !editingQuestion) return null;

    if (editingQuestion.type === "multiple_choice") {
      return (
        <Form.Item
          label="Đáp án đúng"
          name="correct_answer"
          rules={[
            { required: true, message: "Vui lòng chọn đáp án đúng!" },
          ]}
        >
          <Select
            options={["A", "B", "C", "D"].map((value) => ({
              value,
              label: `Đáp án ${value}`,
            }))}
          />
        </Form.Item>
      );
    }

    if (editingQuestion.type === "true_false") {
      return (
        <>
          <Divider orientation="left">Đáp án đúng / sai</Divider>

          {["a", "b", "c", "d"].map((suffix) => (
            <Form.Item
              key={suffix}
              label={`Mệnh đề ${suffix.toUpperCase()}`}
              name={`answer_${suffix}`}
              rules={[
                { required: true, message: "Vui lòng chọn đáp án!" },
              ]}
            >
              <Select
                options={[
                  { value: true, label: "Đúng" },
                  { value: false, label: "Sai" },
                ]}
              />
            </Form.Item>
          ))}
        </>
      );
    }

    if (editingQuestion.type === "short_answer") {
      return (
        <Form.Item
          label="Các đáp án được chấp nhận"
          name="accepted_answers"
          rules={[
            { required: true, message: "Vui lòng nhập đáp án!" },
          ]}
          extra="Nếu có nhiều đáp án, phân cách bằng dấu chấm phẩy (;)."
        >
          <TextArea rows={3} placeholder="Ví dụ: 2; 2.0; 2,0" />
        </Form.Item>
      );
    }

    return null;
  };

  // =====================================
  // RENDER
  // =====================================

  return (
    <div>
      <Space
        align="center"
        style={{
          width: "100%",
          justifyContent: "space-between",
          marginBottom: 8,
        }}
      >
        <Title level={3} style={{ margin: 0 }}>
          Ngân hàng câu hỏi
        </Title>

        <Space>
          <Button
            icon={<UploadOutlined />}
            onClick={() => setImportOpen(true)}
          >
            Nhập Excel
          </Button>
          <Button
            icon={<ReloadOutlined />}
            onClick={fetchQuestions}
            loading={loading}
          >
            Làm mới
          </Button>
        </Space>
      </Space>

      <Paragraph type="secondary">
        Quản lý, tìm kiếm và chỉnh sửa câu hỏi được lưu trên hệ thống.
        Đáp án được lưu riêng và chỉ giáo viên hoặc quản trị viên có quyền truy cập.
      </Paragraph>

      {/* STATISTICS */}

      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={12} md={6}>
          <Card>
            <Space>
              <FileTextOutlined
                style={{ fontSize: 26, color: "#1677ff" }}
              />
              <div>
                <Text type="secondary">Tổng số câu hỏi</Text>
                <Title level={3} style={{ margin: 0 }}>
                  {questions.length}
                </Title>
              </div>
            </Space>
          </Card>
        </Col>

        <Col xs={24} sm={12} md={6}>
          <Card>
            <Space>
              <CheckCircleOutlined
                style={{ fontSize: 26, color: "#52c41a" }}
              />
              <div>
                <Text type="secondary">Trắc nghiệm</Text>
                <Title level={3} style={{ margin: 0 }}>
                  {multipleChoiceCount}
                </Title>
              </div>
            </Space>
          </Card>
        </Col>

        <Col xs={24} sm={12} md={6}>
          <Card>
            <Space>
              <CheckCircleOutlined
                style={{ fontSize: 26, color: "#13c2c2" }}
              />
              <div>
                <Text type="secondary">Đúng / Sai</Text>
                <Title level={3} style={{ margin: 0 }}>
                  {trueFalseCount}
                </Title>
              </div>
            </Space>
          </Card>
        </Col>

        <Col xs={24} sm={12} md={6}>
          <Card>
            <Space>
              <FileTextOutlined
                style={{ fontSize: 26, color: "#722ed1" }}
              />
              <div>
                <Text type="secondary">Trả lời ngắn</Text>
                <Title level={3} style={{ margin: 0 }}>
                  {shortAnswerCount}
                </Title>
              </div>
            </Space>
          </Card>
        </Col>
      </Row>

      {/* FILTERS */}

      <Card style={{ marginBottom: 20 }}>
        <Row gutter={[12, 12]}>
          <Col xs={24} md={8}>
            <Input
              allowClear
              prefix={<SearchOutlined />}
              placeholder="Tìm nội dung hoặc chủ đề..."
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
            />
          </Col>

          <Col xs={12} md={4}>
            <Select
              allowClear
              style={{ width: "100%" }}
              placeholder="Khối lớp"
              value={selectedGrade}
              onChange={setSelectedGrade}
              options={Array.from({ length: 12 }, (_, i) => ({
                value: i + 1,
                label: `Lớp ${i + 1}`,
              }))}
            />
          </Col>

          <Col xs={12} md={4}>
            <Select
              allowClear
              style={{ width: "100%" }}
              placeholder="Loại câu hỏi"
              value={selectedType}
              onChange={setSelectedType}
              options={Object.entries(TYPE_LABELS).map(
                ([value, label]) => ({ value, label })
              )}
            />
          </Col>

          <Col xs={12} md={4}>
            <Select
              allowClear
              style={{ width: "100%" }}
              placeholder="Độ khó"
              value={selectedDifficulty}
              onChange={setSelectedDifficulty}
              options={Object.entries(DIFFICULTY_LABELS).map(
                ([value, label]) => ({ value, label })
              )}
            />
          </Col>

          <Col xs={12} md={4}>
            <Button block onClick={handleResetFilters}>
              Xóa bộ lọc
            </Button>
          </Col>
        </Row>
      </Card>

      {/* QUESTION LIST */}

      <Spin spinning={loading}>
        <Space
          direction="vertical"
          size="middle"
          style={{ width: "100%" }}
        >
          {filteredQuestions.map((question, index) => (
            <Card
              key={question.id}
              title={`Câu hỏi ${index + 1}`}
              extra={
                <Tag color="blue">
                  {TYPE_LABELS[question.type] || question.type}
                </Tag>
              }
            >
              <Space
                direction="vertical"
                size="middle"
                style={{ width: "100%" }}
              >
                <Descriptions size="small" column={{ xs: 1, sm: 3 }}>
                  <Descriptions.Item label="Khối lớp">
                    Lớp {question.grade}
                  </Descriptions.Item>

                  <Descriptions.Item label="Chủ đề">
                    {question.topic || "Chưa phân loại"}
                  </Descriptions.Item>

                  <Descriptions.Item label="Độ khó">
                    <Tag
                      color={
                        question.difficulty === "easy"
                          ? "success"
                          : question.difficulty === "medium"
                            ? "warning"
                            : "error"
                      }
                    >
                      {DIFFICULTY_LABELS[question.difficulty] ||
                        question.difficulty}
                    </Tag>
                  </Descriptions.Item>
                </Descriptions>

                <div>
                  <Text strong>Nội dung câu hỏi</Text>
                  <Paragraph style={{ marginTop: 8, whiteSpace: "pre-wrap" }}>
                    {question.content}
                  </Paragraph>
                </div>

                {question.type === "multiple_choice" && (
                  <div>
                    <Text strong>Các phương án</Text>
                    {["a", "b", "c", "d"].map((suffix) => (
                      <Paragraph
                        key={suffix}
                        style={{ margin: "6px 0" }}
                      >
                        <Text strong>
                          {suffix.toUpperCase()}.
                        </Text>{" "}
                        {question[`option_${suffix}`] || "Chưa có nội dung"}
                      </Paragraph>
                    ))}
                  </div>
                )}

                {question.type === "true_false" && (
                  <div>
                    <Text strong>Các mệnh đề</Text>
                    {["a", "b", "c", "d"].map((suffix) => (
                      <Paragraph
                        key={suffix}
                        style={{ margin: "6px 0" }}
                      >
                        <Text strong>
                          {suffix.toUpperCase()}.
                        </Text>{" "}
                        {question[`statement_${suffix}`] || "Chưa có nội dung"}
                      </Paragraph>
                    ))}
                  </div>
                )}

                <Text type="secondary">
                  Điểm tối đa: {question.max_score ?? "Chưa xác định"}
                </Text>

                <Space wrap>
                  <Button
                    type="primary"
                    icon={<EditOutlined />}
                    onClick={() => handleEdit(question)}
                  >
                    Chỉnh sửa
                  </Button>

                  <Popconfirm
                    title="Xóa câu hỏi này?"
                    description="Câu hỏi và đáp án tương ứng sẽ bị xóa khỏi hệ thống."
                    okText="Xóa"
                    cancelText="Hủy"
                    okButtonProps={{ danger: true }}
                    onConfirm={() => handleDelete(question.id)}
                  >
                    <Button
                      danger
                      icon={<DeleteOutlined />}
                      loading={deletingId === question.id}
                    >
                      Xóa
                    </Button>
                  </Popconfirm>
                </Space>
              </Space>
            </Card>
          ))}

          {!loading && filteredQuestions.length === 0 && (
            <Card>
              <Empty
                description={
                  questions.length === 0
                    ? "Ngân hàng câu hỏi chưa có dữ liệu"
                    : "Không tìm thấy câu hỏi phù hợp"
                }
              />
            </Card>
          )}
        </Space>
      </Spin>

      {/* EDIT MODAL */}

      <Modal
        title="Nhập ngân hàng câu hỏi từ Excel"
        open={importOpen}
        onCancel={() => {
          if (!importing) {
            setImportOpen(false);
            setImportFile(null);
          }
        }}
        onOk={handleImportExcel}
        confirmLoading={importing}
        okText="Nhập câu hỏi"
        cancelText="Hủy"
        destroyOnHidden
      >
        <Paragraph>
          Chọn tệp Excel định dạng .xlsx theo mẫu có sheet tên Questions và đầy đủ các cột bắt buộc.
        </Paragraph>
        <Upload
          accept=".xlsx"
          maxCount={1}
          fileList={importFile ? [importFile].map((file) => ({
            uid: "excel-import",
            name: file.name,
            status: "done",
            originFileObj: file,
          })) : []}
          beforeUpload={(file) => {
            if (!file.name.toLowerCase().endsWith(".xlsx")) {
              message.error("Chỉ chấp nhận file .xlsx");
              return Upload.LIST_IGNORE;
            }
            setImportFile(file);
            return false;
          }}
          onRemove={() => {
            setImportFile(null);
            return true;
          }}
        >
          <Button icon={<UploadOutlined />}>Chọn file Excel</Button>
        </Upload>
      </Modal>

      <Modal
        title="Chỉnh sửa câu hỏi"
        open={Boolean(editingQuestion)}
        onCancel={() => {
          if (!saving) {
            setEditingQuestion(null);
            setAnswerKey(null);
          }
        }}
        onOk={handleSave}
        okText="Lưu thay đổi"
        cancelText="Hủy"
        confirmLoading={saving}
        okButtonProps={{ disabled: !answerKey }}
        destroyOnHidden
        width={720}
      >
        {!answerKey ? (
          <div style={{ textAlign: "center", padding: 32 }}>
            <Spin tip="Đang tải dữ liệu câu hỏi và đáp án..." />
          </div>
        ) : (
          <Form form={form} layout="vertical">
            <Form.Item
              label="Loại câu hỏi"
            >
              <Input
                disabled
                value={
                  TYPE_LABELS[editingQuestion?.type] ||
                  editingQuestion?.type
                }
              />
            </Form.Item>

            <Form.Item
              label="Nội dung câu hỏi"
              name="content"
              rules={[
                { required: true, message: "Vui lòng nhập nội dung câu hỏi!" },
              ]}
            >
              <TextArea rows={4} />
            </Form.Item>

            <Row gutter={12}>
              <Col span={12}>
                <Form.Item
                  label="Khối lớp"
                  name="grade"
                  rules={[
                    { required: true, message: "Vui lòng chọn khối lớp!" },
                  ]}
                >
                  <Select
                    options={Array.from({ length: 12 }, (_, i) => ({
                      value: i + 1,
                      label: `Lớp ${i + 1}`,
                    }))}
                  />
                </Form.Item>
              </Col>

              <Col span={12}>
                <Form.Item
                  label="Độ khó"
                  name="difficulty"
                  rules={[
                    { required: true, message: "Vui lòng chọn độ khó!" },
                  ]}
                >
                  <Select
                    options={Object.entries(DIFFICULTY_LABELS).map(
                      ([value, label]) => ({ value, label })
                    )}
                  />
                </Form.Item>
              </Col>
            </Row>

            <Form.Item
              label="Chủ đề"
              name="topic"
              rules={[
                { required: true, message: "Vui lòng nhập chủ đề!" },
              ]}
            >
              <Input />
            </Form.Item>

            {editingQuestion?.type === "multiple_choice" && (
              <>
                <Divider orientation="left">
                  Các phương án trắc nghiệm
                </Divider>

                {["a", "b", "c", "d"].map((suffix) => (
                  <Form.Item
                    key={suffix}
                    label={`Phương án ${suffix.toUpperCase()}`}
                    name={`option_${suffix}`}
                    rules={[
                      { required: true, message: "Vui lòng nhập phương án!" },
                    ]}
                  >
                    <TextArea rows={2} />
                  </Form.Item>
                ))}
              </>
            )}

            {editingQuestion?.type === "true_false" && (
              <>
                <Divider orientation="left">
                  Các mệnh đề đúng / sai
                </Divider>

                {["a", "b", "c", "d"].map((suffix) => (
                  <Form.Item
                    key={suffix}
                    label={`Mệnh đề ${suffix.toUpperCase()}`}
                    name={`statement_${suffix}`}
                    rules={[
                      { required: true, message: "Vui lòng nhập mệnh đề!" },
                    ]}
                  >
                    <TextArea rows={2} />
                  </Form.Item>
                ))}
              </>
            )}

            <Divider orientation="left">
              Đáp án
            </Divider>

            {renderAnswerKey()}

            {answerKey.explanation && (
              <>
                <Divider orientation="left">
                  Lời giải (chỉ xem)
                </Divider>

                <Paragraph
                  style={{
                    whiteSpace: "pre-wrap",
                    background: "rgba(128,128,128,0.08)",
                    padding: 12,
                    borderRadius: 8,
                  }}
                >
                  {answerKey.explanation}
                </Paragraph>

                <Text type="secondary">
                  Backend hiện chưa hỗ trợ API cập nhật lời giải.
                </Text>
              </>
            )}
          </Form>
        )}
      </Modal>
    </div>
  );
}

export default QuestionReviewPage;
