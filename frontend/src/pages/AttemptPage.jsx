import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import {
  Alert, Button, Card, Empty, Input, Modal, Progress, Radio,
  Space, Spin, Tag, Typography, message,
} from "antd";
import { ClockCircleOutlined, SendOutlined } from "@ant-design/icons";
import api from "../services/api";
import AntiCheatMonitor from "../components_AntiCheatMonitor";

const { Title, Text, Paragraph } = Typography;
const getError = (error) => error?.response?.data?.detail || error?.message || "Có lỗi xảy ra";
const getQuestionText = (q) => q?.content || q?.question_text || q?.text || "Không có nội dung";
const labels = ["a", "b", "c", "d"];

export default function AttemptPage() {
  const { attemptId } = useParams();
  const navigate = useNavigate();
  const [attempt, setAttempt] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [loading, setLoading] = useState(true);
  const [savingId, setSavingId] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [remaining, setRemaining] = useState(null);
  const submittedRef = useRef(false);
  const answersRef = useRef({});
  const questionsRef = useRef([]);
  useEffect(() => {
    answersRef.current = answers;
    questionsRef.current = questions;
  }, [answers, questions]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const response = await api.get(`/attempts/${attemptId}`);
      const data = response.data?.data || {};
      const currentAttempt = data.attempt || {};
      const list = Array.isArray(data.questions) ? data.questions : [];
      setAttempt(currentAttempt);
      setQuestions(list);
      setAnswers(Object.fromEntries(list.map((item) => [item.question_id, item.student_answer])));
      if (currentAttempt.expires_at) {
        setRemaining(Math.max(0, Math.ceil((new Date(currentAttempt.expires_at).getTime() - Date.now()) / 1000)));
      }
      if (currentAttempt.status !== "in_progress") submittedRef.current = true;
    } catch (error) {
      message.error(getError(error));
      navigate("/student/assignments", { replace: true });
    } finally {
      setLoading(false);
    }
  }, [attemptId, navigate]);

  useEffect(() => {
    const timer = window.setTimeout(() => { void load(); }, 0);
    return () => window.clearTimeout(timer);
  }, [load]);

  const save = async (questionId, value) => {
    if (!attempt || attempt.status !== "in_progress") return;
    setAnswers((prev) => ({ ...prev, [questionId]: value }));
    setSavingId(questionId);
    try {
      await api.put(`/attempts/${attemptId}/answers`, {
        question_id: questionId,
        student_answer: value,
      });
    } catch (error) {
      message.error(`Không lưu được câu trả lời: ${getError(error)}`);
    } finally {
      setSavingId("");
    }
  };

  const submit = useCallback(async (automatic = false) => {
    if (!attempt || attempt.status !== "in_progress" || submittedRef.current) return;
    submittedRef.current = true;
    setSubmitting(true);
    try {
      const pendingSaves = questionsRef.current
        .map((item) => {
          const value = answersRef.current[item.question_id];
          if (value === null || value === undefined) return null;
          if (value === "" && (item.question?.type || item.question?.question_type) !== "short_answer") return null;
          return api.put(`/attempts/${attemptId}/answers`, {
            question_id: item.question_id,
            student_answer: value,
          });
        })
        .filter(Boolean);
      await Promise.all(pendingSaves);

      const response = await api.post(`/attempts/${attemptId}/submit`);
      const finalAttempt = response.data?.attempt || response.data?.data?.attempt;
      if (finalAttempt) setAttempt(finalAttempt);
      else await load();
      message.success(automatic ? "Hết giờ. Bài làm đã được nộp tự động." : "Nộp bài thành công!");
    } catch (error) {
      submittedRef.current = false;
      message.error(getError(error));
    } finally {
      setSubmitting(false);
    }
  }, [attempt, attemptId, load]);

  useEffect(() => {
    if (!attempt || attempt.status !== "in_progress" || remaining === null) return undefined;
    if (remaining <= 0) {
      const submitTimer = window.setTimeout(() => { void submit(true); }, 0);
      return () => window.clearTimeout(submitTimer);
    }
    const timer = window.setTimeout(() => setRemaining((value) => Math.max(0, value - 1)), 1000);
    return () => window.clearTimeout(timer);
  }, [attempt, remaining, submit]);

  const answeredCount = useMemo(() => questions.filter((q) => {
    const value = answers[q.question_id];
    if (value === null || value === undefined || value === "") return false;
    if (typeof value === "object") return Object.keys(value).length > 0;
    return true;
  }).length, [answers, questions]);

  const confirmSubmit = () => Modal.confirm({
    title: "Xác nhận nộp bài?",
    content: `Bạn đã trả lời ${answeredCount}/${questions.length} câu. Những câu chưa trả lời sẽ được tính 0 điểm.`,
    okText: "Nộp bài",
    cancelText: "Tiếp tục làm",
    onOk: () => submit(false),
  });

  if (loading) return <div style={{ padding: 48, textAlign: "center" }}><Spin size="large" /></div>;
  if (!attempt) return <Empty description="Không tìm thấy lượt làm bài" />;

  const isActive = attempt.status === "in_progress";
  const formatTime = (value) => `${Math.floor(value / 60).toString().padStart(2, "0")}:${(value % 60).toString().padStart(2, "0")}`;

  return (
    <div>
      <AntiCheatMonitor attemptId={attemptId} active={isActive} />
      <Space align="center" style={{ width: "100%", justifyContent: "space-between", marginBottom: 16 }}>
        <div><Title level={2}>Làm bài kiểm tra</Title><Text type="secondary">Câu trả lời được lưu lên máy chủ khi bạn chọn hoặc nhập đáp án.</Text></div>
        <Tag color={isActive ? "processing" : "success"}>{isActive ? "Đang làm bài" : "Đã kết thúc"}</Tag>
      </Space>
      {isActive ? (
        <Alert showIcon icon={<ClockCircleOutlined />} type={remaining !== null && remaining < 300 ? "warning" : "info"}
          message={`Thời gian còn lại: ${remaining === null ? "—" : formatTime(remaining)}`}
          description={`Đã trả lời ${answeredCount}/${questions.length} câu.`} style={{ marginBottom: 16 }} />
      ) : (
        <Alert type="success" showIcon message="Bài làm đã kết thúc"
          description={`Điểm của bạn: ${attempt.total_score ?? "Đang cập nhật"}/10`} style={{ marginBottom: 16 }} />
      )}

      {questions.length === 0 ? <Empty description="Đề thi không có câu hỏi" /> : questions.map((item, index) => {
        const q = item.question || {};
        const qid = item.question_id;
        const type = q.type || q.question_type;
        const value = answers[qid];
        return (
          <Card key={qid} className="exam-question-card" title={`Câu ${index + 1}`} extra={<Text type="secondary">{item.score ?? "—"} điểm</Text>} style={{ marginBottom: 16 }}>
            <Paragraph>{getQuestionText(q)}</Paragraph>
            {type === "multiple_choice" && (
              <Radio.Group disabled={!isActive || savingId === qid} value={value || undefined}
                onChange={(event) => save(qid, event.target.value)}>
                <Space direction="vertical">
                  {labels.map((key) => <Radio key={key} value={key.toUpperCase()}>{`${key.toUpperCase()}. ${q[`option_${key}`] || ""}`}</Radio>)}
                </Space>
              </Radio.Group>
            )}
            {type === "true_false" && (
              <Space direction="vertical" style={{ width: "100%" }}>
                {labels.map((key) => (
                  <Space key={key} align="center">
                    <Text strong>{key.toUpperCase()}.</Text>
                    <Text>{q[`statement_${key}`] || ""}</Text>
                    <Radio.Group disabled={!isActive || savingId === qid}
                      value={value?.[key] === true ? "true" : value?.[key] === false ? "false" : undefined}
                      onChange={(event) => save(qid, { ...(value || {}), [key]: event.target.value === "true" })}>
                      <Radio value="true">Đúng</Radio><Radio value="false">Sai</Radio>
                    </Radio.Group>
                  </Space>
                ))}
              </Space>
            )}
            {type === "short_answer" && (
              <Input disabled={!isActive} value={value || ""} placeholder="Nhập câu trả lời"
                onChange={(event) => setAnswers((prev) => ({ ...prev, [qid]: event.target.value }))}
                onBlur={(event) => {
                  const text = event.target.value.trim();
                  save(qid, text);
                }} />
            )}
            {savingId === qid && <Text type="secondary">Đang lưu...</Text>}
          </Card>
        );
      })}

      <Card>
        <Space style={{ width: "100%", justifyContent: "space-between" }}>
          <Text>Tiến độ: {answeredCount}/{questions.length} câu</Text>
          {isActive ? <Button type="primary" danger icon={<SendOutlined />} loading={submitting} onClick={confirmSubmit}>Nộp bài</Button> : <Button onClick={() => navigate("/student/assignments")}>Quay lại bài tập</Button>}
        </Space>
        <Progress percent={questions.length ? Math.round(answeredCount / questions.length * 100) : 0} showInfo={false} />
      </Card>
    </div>
  );
}
