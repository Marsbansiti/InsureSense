# InsureSense hoạt động như thế nào?

[English](PROJECT.md) · **Tiếng Việt**

[Tổng quan](../README.vi.md) · [Lịch sử giao dịch mẫu](../examples/history.json) · [Trọng số mô hình](../models/weights.json) · [Kết quả kiểm thử](../reports/metrics.json)

**Vì sao hai người cùng trả một khoản viện phí lại nhận được hai kết quả khác nhau?** Một người có thể đang trả tiền thay cha mẹ. Người kia có thể đang chờ hoàn trả chi phí hoặc chỉ thanh toán phần đồng chi trả. Vì vậy, hệ thống lấy thông tin bảo hiểm từ lời khai của khách hàng và xử lý nội dung giao dịch riêng biệt.

### Từ nghiên cứu đến mô hình thử nghiệm

Trong [bài viết trên Tạp chí Thị trường Tài chính Tiền tệ ngày 11/08/2020](https://thitruongtaichinhtiente.vn/xu-huong-so-hoa-hoat-dong-bancassurance-khuyen-nghi-cho-viet-nam-28483.html), Phạm Xuân Hòe và Lê Phú Lộc đề xuất sử dụng dữ liệu lớn và học máy để gợi ý bảo hiểm sức khỏe và nhân thọ dựa trên các thông tin như hoàn cảnh gia đình, viện phí, học phí và tiền tiết kiệm.

InsureSense thử nghiệm một phần đề xuất này trên dữ liệu mô phỏng. Hệ thống chỉ phân tích giao dịch và ước tính khả năng khách hàng yêu cầu so sánh bảo hiểm sức khỏe. Mô hình dự đoán nhu cầu không sử dụng thông tin gia đình, học phí hay tiền tiết kiệm. Hệ thống không chọn sản phẩm, đánh giá rủi ro sức khỏe, định phí hoặc gửi lời mời đến khách hàng.

![Sau khi kiểm tra sự đồng ý, hệ thống phân tích nội dung giao dịch và hoạt động trên ứng dụng bằng hai mô hình độc lập.](architecture-vi.gif)

## 01 · Theo dõi một yêu cầu

Gửi [history.json](../examples/history.json) đến `POST /review/history`. Ngày đánh giá là 01/04/2026. Hệ thống xem xét 90 ngày trước đó, từ 01/01 đến hết 31/03/2026.

| Ngày | Nội dung | Số tiền | Cách xử lý |
| --- | --- | ---: | --- |
| 27/03/2026 | QR BV đa khoa Mây Vàng | 403.000 đồng | Mô hình nhận diện đây có thể là giao dịch y tế. |
| 30/03/2026 | POS Nhà sách Đồi Trăng | 115.000 đồng | Giao dịch nằm trong khoảng thời gian xét nhưng điểm phân loại thấp hơn ngưỡng. |
| 31/12/2025 | QR Bệnh viện Mây Vàng | 890.000 đồng | Giao dịch nằm ngoài khoảng 90 ngày nên không được đưa vào mô hình. |

API xem xét **hai giao dịch** và nhận diện **một giao dịch có khả năng liên quan đến y tế**. Giá trị `estimated_vnd = 403000` là tổng các giao dịch được gắn nhãn y tế. Số tiền khách hàng thực sự tự chi trả sau khi được hoàn tiền vẫn chưa xác định.

Khách hàng đã đồng ý cho phân tích và khai báo chưa có bảo hiểm nên API trả về `action = compare`. Vì có thêm ít nhất một giao dịch được gắn nhãn y tế, `matches_scenario` nhận giá trị `true`. Điểm dự đoán nhu cầu không tham gia vào điều kiện này.

### Thử thay đổi dữ liệu

| Thay đổi | Kết quả mong đợi |
| --- | --- |
| Đổi 403000 thành 800000 | Tổng tiền thay đổi. Xác suất yêu cầu so sánh vẫn là 75,4%. |
| Đặt `coverage` thành `unknown` | Hệ thống vẫn tổng hợp giao dịch khi có sự đồng ý. Hành động chuyển thành `confirm` và điểm dự đoán nhận giá trị `null`. |
| Đặt `consent` thành `false` | Hệ thống trả về `blocked`, không tính điểm hay tổng chi phí. |

## 02 · Quy tắc xử lý thông tin bảo hiểm

[schemas.py](../schemas.py) kiểm tra dữ liệu đầu vào. [scoring.py](../scoring.py) kiểm tra sự đồng ý trước khi xét tình trạng bảo hiểm. Khi có sự đồng ý, hệ thống có thể phân loại giao dịch ngay cả khi chưa đủ thông tin để dự đoán nhu cầu so sánh.

| Đồng ý | Tình trạng bảo hiểm do khách hàng khai báo | Hành động | Dự đoán nhu cầu |
| --- | --- | --- | --- |
| Không | Bất kỳ | `blocked` | Không tính |
| Có | Bỏ trống hoặc `unknown` | `confirm` | Không tính |
| Có | Bảo hiểm tư nhân hoặc do doanh nghiệp cung cấp | `covered` | Không tính |
| Có | `public` — chỉ có bảo hiểm y tế (BHYT) | `supplement` | Có tính |
| Có | `none` — khai báo chưa có bảo hiểm | `compare` | Có tính |

Giá trị `none` phải do khách hàng khai báo rõ ràng. Việc không tìm thấy khoản đóng phí bảo hiểm trong tài khoản chưa đủ để kết luận. Trong bản thử nghiệm, bên gọi API tự truyền giá trị `consent`. Khi triển khai thực tế, cần xác minh người gọi, phạm vi cho phép, thời hạn hiệu lực và việc rút lại sự đồng ý.

## 03 · Hai mô hình học máy

### Phân loại giao dịch y tế

Hệ thống chuẩn hóa chữ hoa, chữ thường và dấu tiếng Việt rồi tách nội dung thành từng từ và cặp từ liền nhau. Ví dụ, `Nhà thuốc` cho ra `nha`, `thuoc` và `nha thuoc`. Từ điển chỉ giữ những từ hoặc cặp từ xuất hiện trong ít nhất ba mẫu huấn luyện. Trong một giao dịch, mỗi đặc trưng chỉ được tính một lần.

Mô hình hồi quy logistic chuyển các đặc trưng này thành xác suất. Với bộ trọng số đi kèm, ngưỡng nhận diện xấp xỉ **0,3062**. Nhà thuốc cũng bán mỹ phẩm nên tên cửa hàng có thể khiến mô hình phân loại nhầm.

### Dự đoán nhu cầu so sánh

Mục tiêu là ước tính khả năng khách hàng yêu cầu so sánh trong vòng 30 ngày sau khi nhận cùng một lời mời mô phỏng. Mô hình chỉ sử dụng hành vi trên ứng dụng trước thời điểm gửi lời mời.

| Đặc trưng theo thứ tự trả về | Giá trị mẫu | Mức đóng góp vào log-odds |
| --- | ---: | ---: |
| Số phiên truy cập trong 90 ngày | 28 | +0,6091 |
| Số lượt xem trang so sánh trong 90 ngày, biến đổi theo log(1 + số lượt xem) | 8 | +1,1103 |
| Có lưu bảng so sánh trong 90 ngày | 1 | +0,9121 |
| Số ngày kể từ lần truy cập gần nhất | 1 | +0,4761 |

Hệ thống lấy từng giá trị trừ đi trung bình và chia cho độ lệch chuẩn của tập huấn luyện. Nhân giá trị đã chuẩn hóa với hệ số tương ứng sẽ cho bốn phần tử trong `contributions`. Hệ số chặn xấp xỉ −1,9855.

```python
from math import exp

log_odds = -1.9855 + 0.6091 + 1.1103 + 0.9121 + 0.4761
probability = 1 / (1 + exp(-log_odds))
print(f"{probability:.1%}")  # 75.4%
```

Cờ `priority` nhận giá trị `true` khi xác suất đạt ngưỡng khoảng 0,1903. Khi không tính điểm, giá trị mặc định là `false`. Ngưỡng này chỉ phục vụ báo cáo thử nghiệm. Một hồ sơ vẫn có thể đáp ứng ba điều kiện ban đầu dù điểm thấp hơn ngưỡng.

## 04 · Tái lập thí nghiệm

[simulate.py](../simulate.py) dùng giá trị khởi tạo 42 để sinh 15.000 hồ sơ và 149.904 giao dịch ghi nợ. Chương trình mô phỏng phản hồi dựa trên hành vi sử dụng ứng dụng và một thành phần ngẫu nhiên. Các hồ sơ ngoài nhóm nhận lời mời không có nhãn phản hồi. Hệ thống giữ nguyên giá trị thiếu để tránh xem những người này là đã từ chối.

[cohorts.py](../cohorts.py) lọc hồ sơ có sự đồng ý, giữ giao dịch của 90 ngày trước ngày đánh giá và chỉ tính điểm dự đoán nhu cầu cho hai nhóm `none` và `public`. Mỗi khách hàng xuất hiện trong một nhóm duy nhất. Các nhóm cũng sử dụng những hậu tố tên cửa hàng khác nhau.

| Ngày đánh giá | Mục đích | Khách hàng | Giao dịch được phép phân tích | Hồ sơ dự đoán nhu cầu |
| --- | --- | ---: | ---: | ---: |
| 01/04/2025 | Học từ điển, tham số chuẩn hóa và hệ số | 8.000 | 61.356 | 3.211 |
| 01/08/2025 | Chọn ngưỡng tối đa hóa F1 | 2.500 | 19.034 | 1.030 |
| 01/12/2025 | Kiểm thử | 2.500 | 19.222 | 995 |
| 01/04/2026 | Minh họa dự đoán khi chưa có nhãn kết quả | 2.000 | 15.419 | 831 |

[train.py](../train.py) xuất trọng số ra JSON và đối chiếu kết quả dự đoán với scikit-learn. [evaluation.py](../evaluation.py) tính ngưỡng, sai số phân loại và tỷ lệ quan sát thực tế theo từng khoảng xác suất. API chỉ cần trọng số khi chạy. Hãy khởi động lại API sau khi thay trọng số.

[batch.py](../batch.py) sử dụng SQLite trong bộ nhớ. Phép [LEFT JOIN](../summary.sql) giữ lại khách hàng có số giao dịch phù hợp bằng 0. Nếu khách hàng không đồng ý cho phân tích, tổng tiền được để trống.

| Tệp tạo trên máy | Nội dung |
| --- | --- |
| `reports/demo_predictions.csv` | Kết quả xử lý của 2.000 hồ sơ minh họa |
| `reports/matches.csv` | 111 hồ sơ có sự đồng ý, khai báo chưa có bảo hiểm và có giao dịch được gắn nhãn y tế |

## 05 · Phân tích sai số

| Kết quả trên tập kiểm thử | Giao dịch y tế | Yêu cầu so sánh |
| --- | ---: | ---: |
| Dự đoán có, thực tế có | 1.772 | 112 |
| Dự đoán có, thực tế không | 73 | 198 |
| Dự đoán không, thực tế có | 305 | 46 |
| Dự đoán không, thực tế không | 17.072 | 639 |
| Điểm Brier của mô hình | 0,0178 | 0,1085 |
| Điểm Brier khi luôn dùng tỷ lệ của tập huấn luyện | 0,0993 | 0,1336 |

Trong 310 khách hàng được dự đoán sẽ yêu cầu so sánh, **198 người không yêu cầu**. Kết quả cho thấy vì sao cần xem xét cả số trường hợp dự đoán nhầm lẫn số trường hợp bị bỏ sót. Do thí nghiệm không có nhóm đối chứng không nhận lời mời, ta cũng chưa thể đo tác động của việc gửi lời mời.

Sau lần thử đầu tiên, chương trình tạo dữ liệu đã được điều chỉnh vì các nhãn giao dịch quá dễ nhận diện. Kết quả trên chỉ phản ánh khả năng học các quy luật mô phỏng. Muốn đánh giá hiệu quả tại một ngân hàng Việt Nam, cần một tập kiểm thử độc lập, phù hợp với bối cảnh triển khai.

## 06 · Quy cách API

Gửi yêu cầu với `Content-Type: application/json`. Mọi yêu cầu POST đều cần trường Boolean `consent`. Nếu khách hàng đồng ý và khai báo `none` hoặc `public`, cần cung cấp đủ bốn trường số nguyên mô tả hoạt động trên ứng dụng. Trường ngoài quy định hoặc kiểu dữ liệu không hợp lệ sẽ trả về HTTP 422.

| Trường | Giá trị hợp lệ |
| --- | --- |
| `sessions`, `days` | 0–90 |
| `views` | 0–30 |
| `saved` | 0 hoặc 1 |
| `description` | 1–120 ký tự, không bắt buộc khi gọi `/review` |
| `as_of`, `date_posted` | Ngày theo định dạng ISO, ví dụ 2026-04-01 |
| `debits` | Danh sách từ 0 đến 500 giao dịch khi gọi `/review/history` |
| `reference` | Mã duy nhất trong một yêu cầu, dài 1–32 ký tự gồm chữ cái ASCII, chữ số, dấu gạch dưới hoặc gạch nối |
| `vnd` | Số nguyên dương, tối đa 1.000.000.000.000 đồng |

Mỗi giao dịch trong lịch sử phải có `reference`, `date_posted`, `description` và `vnd`. API từ chối yêu cầu có mã giao dịch trùng lặp. Hệ thống bỏ qua giao dịch trong ngày đánh giá, trong tương lai hoặc quá 90 ngày. Khi khách hàng đã đồng ý và danh sách trống, số giao dịch trả về là 0.

**Phạm vi sử dụng.** Chỉ chạy dịch vụ trên máy cá nhân với dữ liệu giả lập. Không gửi dữ liệu ngân hàng thật. Trước khi triển khai cần có xác thực, kiểm soát truy cập, đánh giá bảo vệ dữ liệu, kiểm định độc lập và theo dõi sai số theo nhóm khách hàng cũng như theo thời gian.
