db.createUser(
    {
        user: "evaluator",
        pwd: "evaluator",
        roles: [
            {
                role: "readWrite",
                db: "automl"
            }
        ]
    }
);