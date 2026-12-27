# Upgrade a small Spring Boot 2.7 app with a rule-based recipe

`pom.xml` and `src/` are the app before the upgrade. No model is used.
You need Maven and JDK 17 or later. The first run downloads a lot.

1. Run the tests on the old version. Expect 3 of 3 to pass.

       mvn -q -B test

2. Run the OpenRewrite recipe. It edits the files in place, so work on a copy.

       mvn -B -U org.openrewrite.maven:rewrite-maven-plugin:run \
         -Drewrite.recipeArtifactCoordinates=org.openrewrite.recipe:rewrite-spring:RELEASE \
         -Drewrite.activeRecipes=org.openrewrite.java.spring.boot3.UpgradeSpringBoot_3_5

3. Run the tests again. Expect 1 of 3 to fail: `GET /orders/` was 200 and is now 404.
4. Apply `the-fix.patch` with `patch -p1 < the-fix.patch`, and run the tests. Expect 3 of 3 to pass.

`after-the-recipe.patch` is what the recipe changed when this was run on 26 December 2026,
on JDK 21. It took about 90 seconds with downloads. `RELEASE` picks the newest recipe, so
your result can differ.
