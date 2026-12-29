package lab.docs.session;

import org.springframework.test.context.TestPropertySource;

@TestPropertySource(properties = "docs.owner=lock")
class LockOwnersTest extends OwnersTestBase {
}
