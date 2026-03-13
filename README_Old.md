# kt-amore-pii

## English

This repository is for investigating and documenting false positives in image-based PII masking, especially cases where business-critical numeric values such as `CAS NO.`, `FEMA NO.`, material codes, or product identifiers are incorrectly recognized as personal data and get masked.

The current focus is on Azure Language Text PII Redaction scenarios where numeric strings extracted from images can be misclassified as phone numbers or other PII types, even though those values must be preserved as operational data. The goal of this repository is to collect reproducible examples, review notes, and practical guidance for handling those cases.

Six sample images received from the customer are stored in `assets/reference-images/` and are intended to be used as the baseline dataset for reproducing and reviewing these false positive patterns.

### Issues Covered

- False positives that occur when PII detection is applied after OCR or text extraction from images
- Cases where chemical identifiers such as `CAS NO.` are incorrectly classified as phone numbers or similar PII entities
- Criteria for distinguishing business data that must be retained from data that should actually be masked
- Reproducible examples and guidance that can be shared with Azure stakeholders and related teams

### Suggested Use

1. Store false positive or edge-case sample images under `assets/reference-images/`.
2. Record which strings were incorrectly masked and why they should be preserved.
3. Once a technical stack is chosen, add code and tests for OCR, PII detection, and post-processing validation.
4. Document exception rules, whitelist candidates, post-processing strategies, and operational guidance based on the findings.

### Expected Outputs

- Reproducible sample images and lists of problematic strings
- Classified false positive patterns
- Draft criteria for business numeric data that must not be masked
- Operational guidance to review before applying the service in production

## 한글

이 저장소는 이미지 내 텍스트를 대상으로 PII 마스킹을 적용할 때, `CAS NO.`, `FEMA NO.`, 원료 코드, 품목 식별값 같은 업무상 보존해야 하는 숫자 데이터가 개인정보로 오인되어 마스킹되는 이슈를 분석하고 대응 가이드를 정리하기 위한 저장소입니다.

현재 문제의식은 Azure Language Text PII Redaction 기반 검토 과정에서, 이미지에서 추출된 숫자 문자열이 전화번호 등으로 잘못 분류되어 원본 보존이 필요한 데이터까지 마스킹될 수 있다는 점입니다. 이 저장소는 해당 오탐 사례를 정리하고, 재현 가능한 샘플과 검토 메모, 대응 방향을 축적하는 것을 목표로 합니다.

현재 고객으로부터 전달받은 샘플 이미지 6장을 `assets/reference-images/` 아래에 보관하고 있으며, 이 파일들을 기준으로 오탐 패턴을 재현하고 검토할 수 있습니다.

### 다루는 이슈

- 이미지에서 OCR 또는 텍스트 추출 후 PII 탐지를 수행할 때 발생하는 오탐
- `CAS NO.` 같은 화학물질 식별 번호가 전화번호 등으로 잘못 분류되는 문제