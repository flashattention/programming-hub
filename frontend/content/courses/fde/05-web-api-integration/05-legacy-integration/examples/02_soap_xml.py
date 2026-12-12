"""예제 2: SOAP 응답과 Fault 를 네임스페이스와 함께 파싱하기"""

import xml.etree.ElementTree as ET

NS = {
    "soap": "http://schemas.xmlsoap.org/soap/envelope/",
    "h": "urn:hanbit:orders",
}

response = b"""<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <GetOrderResponse xmlns="urn:hanbit:orders">
      <Order>
        <OrderId>HB-7001</OrderId>
        <Status>PAID</Status>
        <Amount>42000</Amount>
      </Order>
    </GetOrderResponse>
  </soap:Body>
</soap:Envelope>
"""

root = ET.fromstring(response)
order = root.find(".//h:Order", NS)
print("order:", order.findtext("h:OrderId", namespaces=NS), order.findtext("h:Status", namespaces=NS), order.findtext("h:Amount", namespaces=NS))

fault = b"""<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
  <soap:Body>
    <soap:Fault>
      <faultcode>soap:Server</faultcode>
      <faultstring>WMS is temporarily unavailable</faultstring>
    </soap:Fault>
  </soap:Body>
</soap:Envelope>
"""

fault_root = ET.fromstring(fault)
fault_el = fault_root.find(".//soap:Fault", NS)
print("fault:", fault_el.findtext("faultcode"), fault_el.findtext("faultstring"))
