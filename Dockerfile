FROM 011528271222.dkr.ecr.ap-northeast-1.amazonaws.com/python:alpine-3.10.12-v1.0-multi

ARG USERNAME=nonroot
ARG USER_UID=1000
ARG USER_GID=$USER_UID
RUN addgroup --gid $USER_GID -S $USERNAME \
    && adduser --uid $USER_UID -G ${USERNAME} -S $USERNAME

# 由 pipeline（build_rde.yaml）注入，后续装 pip 依赖时使用
ARG ART_NAME=$ART_NAME
ARG AWS_ACCOUNT=$AWS_ACCOUNT
ARG AWS_REGION=$AWS_REGION
ARG CODE_ART_AUTH_TOKEN=${CODE_ART_AUTH_TOKEN}

# 测试服务监听端口，供后续 Pod 公网暴露使用
ARG SERVICE_PORT=8080

RUN mkdir -p /code/result \
    && chown $USERNAME:$USERNAME /code/result
WORKDIR /code

# 装 pip 依赖（CodeArtifact 私有源，token 与域名参数由 pipeline 注入）
COPY requirements.txt /code/requirements.txt
RUN pip install --no-cache-dir -r /code/requirements.txt -i https://aws:$CODE_ART_AUTH_TOKEN@$ART_NAME-$AWS_ACCOUNT.d.codeartifact.$AWS_REGION.amazonaws.com/pypi/pypi-group/simple/

# 拷贝 CWPP 模拟样本文件
COPY --chown=$USERNAME:$USERNAME assets/cwpp_simulate_spite /code/cwpp_simulate_spite

# 拷贝 web 测试服务（探活/公网暴露验证）与定时任务调度服务
COPY --chown=$USERNAME:$USERNAME service /code/service
RUN chmod +x /code/service/entrypoint.sh

# 拷贝 SDK、配置与公共模块，供测试用例与调度服务使用
COPY --chown=$USERNAME:$USERNAME sdk /code/sdk
COPY --chown=$USERNAME:$USERNAME config /code/config
COPY --chown=$USERNAME:$USERNAME utils /code/utils
COPY --chown=$USERNAME:$USERNAME testsuites /code/testsuites

# 确保模拟样本具有可执行权限
RUN chmod +x /code/cwpp_simulate_spite/masscan \
    && rm -rf /tmp/* /var/tmp/*

USER $USERNAME

# 测试服务监听端口（供 Pod / Service 公网暴露）
ENV PORT=$SERVICE_PORT
EXPOSE 8080

# 同时启动测试服务与定时调度服务（调度配置见 config/config.yaml）
CMD ["/code/service/entrypoint.sh"]
