package lab.docs.session;

import org.springframework.test.context.TestPropertySource;

@TestPropertySource(properties = "docs.owner=actor")
class ActorOwnersTest extends OwnersTestBase {
}
