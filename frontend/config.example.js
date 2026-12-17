// Mẫu file cấu hình. deploy.sh tự tạo config.js với giá trị thật (Outputs của stack CloudFormation).
// Chạy thử trên máy: copy file này thành config.js rồi điền URL.
window.PQS_CONFIG = {
  API_URL: "https://<rest-api-id>.execute-api.us-east-1.amazonaws.com/prod",
  WS_URL: "wss://<ws-api-id>.execute-api.us-east-1.amazonaws.com/prod",
};
