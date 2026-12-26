d <- read.csv(".cache/model.csv")
train <- subset(d, year == 2024)
test <- subset(d, year == 2025)
m1 <- y ~ tmpf + p01i + sknt + active
m2 <- update(m1, . ~ . + income + ba + black + unemployed)
m3 <- update(m2, . ~ . + weekend + factor(quarter) + near + km)
evaluate <- function(formula) {
  fit <- glm(formula, data = train, family = binomial())
  stopifnot(fit$converged, !anyNA(coef(fit)))
  p <- predict(fit, test, type = "response")
  pos <- test$y == 1
  n <- sum(pos)
  auc <- (sum(rank(p)[pos]) - n * (n + 1) / 2) / (n * sum(!pos))
  c(auc = auc, brier = mean((p - test$y)^2),
    fires_flagged = sum(!pos & p >= .8), alarms_missed = sum(pos & p < .8),
    recall = mean(p[pos] >= .8), fire_specificity = mean(p[!pos] < .8),
    precision = mean(pos[p >= .8]))
}
forms <- list(M1=m1, M2=m2, M3=m3)
scores <- t(sapply(forms, evaluate))
print(scores)
print(sapply(c(.70, .80, .90), function(t) {
  p <- predict(glm(m3, data=train, family=binomial()), test, type="response")
  c(fires_flagged=sum(test$y==0 & p>=t), alarms_missed=sum(test$y==1 & p<t))
}))
print(sapply(forms, function(f) evaluate(update(f, . ~ . - active))["auc"]))
print(mean((test$y - mean(train$y))^2))
write.csv(scores, ".cache/scores.csv")
