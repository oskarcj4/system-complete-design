package lab.encargos;

import org.springframework.stereotype.Component;

@Component
public class EsperaTarea implements Tarea {
    @Override
    public void hacer(Encargo encargo) throws InterruptedException {
        Thread.sleep(encargo.duracionMs());
    }
}
