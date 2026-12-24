# beliefgraph-lab

Mô hình đồ chơi exact (mọi xác suất/kỳ vọng là `Fraction`, thư viện
chuẩn thuần) về **phát hiện và giải quyết xung đột trong bộ nhớ agent
dùng chung dài hạn**: một fact mới ở topic này có thể âm thầm vô hiệu
một phán đoán cũ ở topic khác, và hai người có thể bất đồng. Lab tách
riêng bốn giai đoạn — **phát hiện** xung đột lúc ghi, **sửa bền**
(retire fact thua), **phục vụ sạch** (giá trị đúng mà không kèm giá trị
cũ), **trả lời đúng** — và đếm toàn bộ census hữu hạn để hỏi: câu trả
lời đúng che được bao nhiêu bộ nhớ chưa sửa, và chính sách giải quyết
nào thắng ở đâu?

Lấy cảm hứng từ abstract của *BeliefGraph: Query-Independent Conflict
Detection and Resolution for Long-Term Agent Memory*
(arXiv:2612.36217, nộp 22/12/2026): một người dùng phát hiện 30/30 xung
đột cài sẵn, sửa bền 27/30, phục vụ giá trị đúng không kèm giá trị cũ
26/30; tập so sánh trả lời đúng 28/30 (93,3%), nhớ 89/90 fact thường
(98,9%); 20 xung đột hai người: 20/20 khi người quyết, 19/20 khi chủ
topic quyết, không retire fact nào khi chưa có quyết định ghi lại.
Lab này **không tái lập** hệ thống, benchmark hay số liệu của tác giả.
Mọi mô hình dưới đây do lab tự định nghĩa tường minh để đếm được toàn
bộ.

## Mô hình

- **Phễu giai đoạn**: phát hiện `d`, sửa bền có điều kiện `r`, phục vụ
  sạch có điều kiện `c`, người trả lời chọn giá trị mới khi cả hai cùng
  được phục vụ với xác suất `a`. Số lồng nhau 30/27/26 trên 30 hàm ý
  tỉ lệ có điều kiện `r = 9/10`, `c = 26/27`.
- **Đồ thị topic**: kiểm tra lúc ghi chỉ nhìn được `h` liên kết; census
  khoảng cách mọi cặp topic trên path/cycle/star/cây nhị phân/đầy đủ.
- **Thứ tự ghi**: census mọi hoán vị thứ tự ghi, chính sách
  newest-wins / owner-wins / majority.
- **Hai người**: owner đúng với xác suất `p`, câu mới nhất đúng `q`,
  người quyết đúng `19/20` và phản hồi `4/5`; chờ người thì không
  retire khi chưa có quyết định nhưng để lại phần chưa giải quyết.
- **Detector**: census điểm xung đột/fact thường, ngưỡng quét toàn bộ,
  precision theo tỉ lệ xung đột trong mọi lần ghi (Bayes).
- **Sửa lúc truy vấn so lúc ghi**: mỗi kỳ mỗi reader truy vấn fact với
  xác suất `q`; sửa chỉ xảy ra ở truy vấn đầu tiên chạm vào xung đột.
- **Lan truyền**: fact gốc đổi, fact suy diễn treo trên cây, sửa lan
  qua mỗi cạnh độc lập; và bản sao (replica) sửa dần, đọc theo quorum.
- **Bỏ phiếu người viết**: `k` người viết độ chính xác `3/5`, sốc chung
  (cùng sao chép một nguồn) với xác suất `ρ`.

## Phát hiện chính

1. **Trả lời đúng che bộ nhớ chưa sửa, và khoảng che phình nhanh hơn
   phễu sụp.** Mỗi giai đoạn `9/10`: phát hiện 90,00%, sửa bền 81,00%,
   phục vụ sạch 72,90% nhưng trả lời đúng 97,29% — khoảng che 24,39
   điểm. Mỗi giai đoạn `4/5`: phục vụ sạch còn 51,20%, trả lời vẫn
   95,12% (khoảng che 43,92 điểm); giai đoạn `3/5`: phục vụ sạch
   21,60%, trả lời 92,16%. Người trả lời chọn-mới-nhất hoàn hảo thì
   trả lời đúng 100% kể cả khi phục vụ sạch chỉ 1/8. Đo riêng
   detect/repair/serve như abstract là bắt buộc, không phải trang trí.
2. **Tầm nhìn của kiểm tra lúc ghi là tính chất đồ thị, không phải
   tính chất detector.** 12 topic: path nhìn 3 hop chỉ thấy 45,45% cặp
   topic (30/66 cặp phải xét), cycle 54,55%, cây nhị phân 15 topic
   50,48%; star nhìn 2 hop thấy 100% nhưng phải xét toàn bộ 66 cặp —
   độ phủ 100% và chi phí xét mọi cặp là cùng một con số. Xung đột
   xuyên topic ở xa hơn `h` hop không thể được phát hiện lúc ghi, bất
   kể mô hình so sánh tốt đến đâu.
3. **Owner-wins là chính sách duy nhất bất biến theo thứ tự ghi.**
   Census mọi thứ tự: owner + hai người nói ngược, newest-wins kết
   thúc ở giá trị của owner chỉ 33,33% thứ tự, majority 0% (owner bị
   áp đảo phiếu), owner-wins 100% theo định nghĩa. Hoà phiếu 2–2 thì
   majority sụp thành newest-wins (50/50). Thứ tự ghi là nhiễu mà chỉ
   quy tắc theo vai trò mới xoá được; majority xoá nhiễu thứ tự bằng
   cách xoá luôn quyền của owner.
4. **Chờ người quyết mua độ đúng bằng phần chưa giải quyết; chờ-rồi-
   owner trội hơn owner thuần khi người quyết giỏi hơn owner.** Owner
   đúng `3/5`, mới nhất `7/10`, người quyết `19/20` phản hồi `4/5`:
   owner-wins 60,00%, newest-wins 70,00%, chờ người 76,00% đúng nhưng
   20,00% chưa giải quyết và 0% retire-không-quyết-định, chờ-rồi-owner
   88,00% đúng, 0% chưa giải quyết, 20,00% retire không quyết định.
   Khi owner giỏi bằng người quyết (`19/20`), chờ không thêm gì:
   95,00% cả hai cách. "Không retire khi chưa có quyết định" và
   "không để xung đột treo" là hai cam kết loại trừ nhau một phần
   đúng bằng tỉ lệ người không phản hồi.
5. **Precision của detector sụp theo độ hiếm của xung đột, recall
   fact thường là giá phải trả.** Census điểm cố định, ngưỡng giữa:
   sensitivity 76,67%, recall fact thường 94,44%, nhưng precision
   60,53% khi xung đột chiếm 1/10 lần ghi và chỉ 12,23% khi chiếm
   1/100. Ngưỡng thấp hơn: sensitivity 93,33%, recall thường 66,67%,
   precision 2,75% ở prevalence 1/100 — gần như mọi lần retire là
   retire oan fact tốt. Báo sensitivity mà không báo prevalence và
   recall thường là báo một nửa.
6. **Sửa lúc truy vấn: một reader thì đúng 1 lần phục vụ cũ kỳ vọng,
   nhiều reader thì phình theo độ đồng thời.** Đồng nhất thức: 1
   reader, mọi `q`, kỳ vọng số lần phục vụ giá trị cũ trước khi sửa
   đúng bằng 1 (chính truy vấn sửa chữa cũng đọc bộ nhớ chưa sửa).
   20 reader, `q = 1/20`: 1,559; `q = 1/5`: 4,047; `q = 1/2`: 10,000.
   Ngược lại xung đột hiếm khi được hỏi thì sống lâu: `q = 1/100`, 1
   reader, sau 52 kỳ vẫn 59,30% chưa từng được truy vấn — bộ nhớ chưa
   sửa mà benchmark trả lời không bao giờ chạm tới.
7. **Hình dạng cây suy diễn quyết định độ cũ, không phải độ tốt của
   từng cạnh.** Sửa lan qua cạnh `9/10`: chain-12 còn 40,20% fact cũ,
   balanced-15 20,85%, star-12 9,17%; chain-30 tới 68,08%. Chỉ sửa
   trực tiếp (depth 1) để lại 83,33% ở chain-12 và 93,33% ở chain-30
   nhưng 0% ở star. Fact ở độ sâu `d` cũ với xác suất `1 − s^d`: độ
   sâu là luỹ thừa, nên rút ngắn chuỗi suy diễn đáng giá hơn tăng độ
   tin cậy từng cạnh.
8. **Quorum vô ích đúng lúc cần nhất; bỏ phiếu bị chặn bởi sốc
   chung.** Bản sao đã sửa 1/2: đọc quorum 1/3/5 đều phục vụ cũ
   50,00% (đồng nhất thức). Đã sửa 9/10: quorum 1 → 10,00%, quorum 3
   → 2,80%, quorum 5 → 0,86%. Thời gian sửa hết mọi bản sao (mỗi kỳ
   mỗi bản sao sửa với xác suất 1/2): 1 bản sao 2,000 kỳ, 10 bản sao
   4,726, 50 bản sao 6,991 — đuôi chậm nhất quyết định. Bỏ phiếu
   người viết độ chính xác `3/5`: độc lập, đa số đúng 60,00% (k=1) →
   78,69% (k=15); sốc chung `ρ = 1/2` chặn ở 69,34%; `ρ = 1` đứng yên
   60,00% mọi k — thêm người viết cùng sao chép một nguồn không thêm
   thông tin.

## Chạy

```bash
python3 -m unittest discover -s tests   # 29 test
python3 -m benchmarks.bench             # 8 bảng exact
```

## English summary

Exact toy model (all probabilities are `Fraction`s, standard library
only) of conflict detection and resolution in long-term shared agent
memory, inspired by the abstract of BeliefGraph (arXiv:2612.36217);
it does not reproduce the authors' system or benchmark. Findings:
correct answers hide unrepaired memory and the hiding gap grows
faster than the detect→repair→serve funnel collapses (each stage 4/5:
serve-clean 51.20%, answer 95.12%); write-time check coverage is a
graph property (3 hops on a 12-topic path see 45.45% of pairs; a star
sees 100% at 2 hops only by examining all pairs); owner-wins is the
only write-order-invariant policy and majority can vote the owner
down to 0%; waiting for a human buys accuracy with unresolved
conflicts, and wait-then-owner dominates owner-only exactly when the
human is more accurate than the owner; detector precision collapses
with conflict prevalence (60.53% at 1/10 vs 12.23% at 1/100) while
ordinary-fact recall pays for sensitivity; query-time repair costs
exactly 1 expected stale serve with one reader at any query rate but
10.000 with 20 readers at q=1/2, and rarely-queried conflicts survive
(59.30% untouched after 52 periods at q=1/100); derivation-tree shape
decides staleness (edge repair 9/10: chain-30 68.08% stale vs star-12
9.17%); read quorums are useless at exactly half-repaired (50.00% for
quorum 1/3/5) and writer voting is capped by common-shock copying
(78.69% independent vs 60.00% at full shock, k=15).

## Giấy phép

MIT.
