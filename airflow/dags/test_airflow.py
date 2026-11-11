from airflow.sdk import dag, task


@dag(dag_id="prueba_airflow", schedule=None)
def prueba_airflow():
    @task
    def comprobar_ejecucion():
        print("Airflow ejecutó la tarea correctamente.")

    comprobar_ejecucion()


prueba_airflow()