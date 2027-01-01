package com.techbankglobal.jobs;
import com.techbankglobal.jobs.notification.MetaWhatsAppClient;import okhttp3.mockwebserver.*;import org.junit.jupiter.api.*;
class MetaWhatsAppClientTest {
private MockWebServer server;
@BeforeEach void start()throws Exception{server=new MockWebServer();server.start();}
@AfterEach void stop()throws Exception{server.shutdown();}
private MetaWhatsAppClient client(){return new MetaWhatsAppClient("http://127.0.0.1:"+server.getPort(),"v21.0","test-token","12345","job_alert","en_US");}
@Test void successStoresProviderId()throws Exception{server.enqueue(new MockResponse().setResponseCode(200).setHeader("Content-Type","application/json").setBody("{\"messages\":[{\"id\":\"wamid.abc\"}]}"));Assertions.assertEquals("wamid.abc",client().send("923001234567","Java Developer","Example","https://example.org").messageId());RecordedRequest req=server.takeRequest();Assertions.assertEquals("/v21.0/12345/messages",req.getPath());Assertions.assertTrue(req.getBody().readUtf8().contains("job_alert"));}
@Test void rateLimitRetryable() {server.enqueue(new MockResponse().setResponseCode(429));Assertions.assertTrue(client().send("923001234567","Java","Example","https://example.org").retryable());}
@Test void serverErrorUncertain() {server.enqueue(new MockResponse().setResponseCode(503));Assertions.assertTrue(client().send("923001234567","Java","Example","https://example.org").uncertain());}
}
